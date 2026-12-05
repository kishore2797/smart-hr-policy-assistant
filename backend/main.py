from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
import os
import uuid
import time
import json
import re
import math
from collections import Counter
from dotenv import load_dotenv

load_dotenv()

MIN_CITATION_SCORE = float(os.environ.get("MIN_CITATION_SCORE", "0.15"))
POLICY_NOT_FOUND_MESSAGE = os.environ.get("POLICY_NOT_FOUND_MESSAGE", "Not found in policy")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_sample_policies()
    yield


app = FastAPI(
    title="Smart HR Policy Assistant API",
    description="RAG + Agent powered HR chatbot — answers policy, leave, benefits questions from company docs",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
_cors_origins = [origin.strip() for origin in os.environ.get("CORS_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_origins != ["*"],
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD"],
    allow_headers=["*"],
)

# ─── In-Memory Stores ────────────────────────────────────────
# Vector store: list of {id, document_id, chunk_index, text, embedding, metadata}
vector_store: List[Dict[str, Any]] = []

# Uploaded documents metadata
documents: List[Dict[str, Any]] = []

# Chat history per session
chat_sessions: Dict[str, List[Dict[str, Any]]] = {}

# Analytics
analytics: Dict[str, Any] = {
    "total_queries": 0,
    "queries_by_category": {},
    "avg_response_time": 0,
    "total_response_time": 0,
    "escalated": 0,
    "resolved": 0,
    "feedback_positive": 0,
    "feedback_negative": 0,
}

# ─── Mock HRIS Data (simulates real HRIS API) ────────────────
HRIS_EMPLOYEES = {
    "EMP001": {
        "id": "EMP001", "name": "Priya Sharma", "department": "Engineering",
        "role": "Senior Software Engineer", "manager": "Rajesh Kumar",
        "join_date": "2021-03-15",
        "leave_balance": {"casual": 8, "sick": 7, "earned": 12, "parental": 180, "bereavement": 5},
        "benefits": {
            "plan": "PPO Premium", "dependents": 3,
            "dental": True, "vision": True,
            "fsa_balance": 1200.00, "hsa_balance": 3500.00,
            "life_insurance": "2x salary",
            "enrollment_status": "active",
        },
    },
    "EMP002": {
        "id": "EMP002", "name": "Alex Johnson", "department": "Marketing",
        "role": "Marketing Manager", "manager": "Sarah Chen",
        "join_date": "2022-07-01",
        "leave_balance": {"casual": 5, "sick": 10, "earned": 8, "parental": 180, "bereavement": 5},
        "benefits": {
            "plan": "HDHP Basic", "dependents": 1,
            "dental": True, "vision": False,
            "fsa_balance": 0, "hsa_balance": 2100.00,
            "life_insurance": "1x salary",
            "enrollment_status": "active",
        },
    },
    "EMP003": {
        "id": "EMP003", "name": "Maria Garcia", "department": "Sales",
        "role": "Account Executive", "manager": "David Park",
        "join_date": "2023-01-10",
        "leave_balance": {"casual": 10, "sick": 10, "earned": 15, "parental": 180, "bereavement": 5},
        "benefits": {
            "plan": "PPO Standard", "dependents": 0,
            "dental": True, "vision": True,
            "fsa_balance": 800.00, "hsa_balance": 0,
            "life_insurance": "1x salary",
            "enrollment_status": "active",
        },
    },
}

# ─── Sample Policy Knowledge Base ────────────────────────────
SAMPLE_POLICIES = [
    {
        "id": "policy-leave-001",
        "title": "Leave Policy",
        "category": "leave",
        "sections": [
            {
                "section": "Section 4.1 — Casual Leave",
                "content": "All full-time employees are entitled to 12 days of casual leave per calendar year. Casual leave is credited on January 1st each year. Unused casual leave cannot be carried forward to the next year and will lapse on December 31st. Casual leave can be taken for a minimum of half a day and a maximum of 3 consecutive days. Employees must notify their reporting manager at least 24 hours in advance for planned casual leave.",
                "page": 8,
            },
            {
                "section": "Section 4.2 — Sick Leave",
                "content": "Employees are entitled to 10 days of sick leave per calendar year. Sick leave may be availed in case of illness, injury, or medical appointments. For sick leave exceeding 3 consecutive days, a medical certificate from a registered medical practitioner is required. Unused sick days up to 5 may be carried over to the next calendar year, with a maximum accumulation cap of 30 days. Sick leave is credited on January 1st each year.",
                "page": 9,
            },
            {
                "section": "Section 4.3 — Earned Leave / Paid Time Off",
                "content": "Full-time employees earn 15 days of paid time off (earned leave) per calendar year, accrued at 1.25 days per month. Earned leave can be accumulated up to a maximum of 45 days. Employees may encash up to 10 days of unused earned leave at the end of the calendar year, subject to manager approval. A minimum of 5 days earned leave must be taken consecutively once per year (mandatory vacation). Earned leave requests must be submitted at least 2 weeks in advance for periods exceeding 3 days.",
                "page": 10,
            },
            {
                "section": "Section 4.4 — Parental Leave",
                "content": "Primary caregivers are entitled to 26 weeks (180 calendar days) of paid parental leave for the birth or adoption of a child. Secondary caregivers are entitled to 4 weeks (28 calendar days) of paid parental leave. Parental leave must commence within 8 weeks before or after the date of delivery/adoption. During parental leave, all benefits including health insurance continue without interruption. Employees must notify HR at least 8 weeks before the expected date of delivery/adoption.",
                "page": 11,
            },
            {
                "section": "Section 4.5 — Bereavement Leave",
                "content": "Employees are entitled to 5 days of paid bereavement leave in the event of the death of an immediate family member (spouse, parent, child, sibling, grandparent, or in-law). An additional 3 days of unpaid leave may be granted upon request. Bereavement leave must be taken within 30 days of the date of death. Employees should notify their manager as soon as practicable.",
                "page": 12,
            },
        ],
    },
    {
        "id": "policy-benefits-001",
        "title": "Employee Benefits Guide",
        "category": "benefits",
        "sections": [
            {
                "section": "Section 2.1 — Health Insurance Plans",
                "content": "The company offers two health insurance plans: PPO (Preferred Provider Organization) and HDHP (High Deductible Health Plan). PPO Premium: $450/month employee contribution, $20 copay, $1,500 deductible, covers in-network and out-of-network providers. PPO Standard: $350/month, $30 copay, $2,000 deductible, in-network only. HDHP Basic: $200/month, no copay until deductible met, $3,000 deductible, HSA-eligible. All plans include prescription drug coverage, mental health services, and preventive care at no additional cost.",
                "page": 5,
            },
            {
                "section": "Section 2.2 — Dental and Vision",
                "content": "Dental coverage is included in all health plans at no additional cost. Coverage includes two preventive visits per year, basic restorative procedures at 80% coverage, and major procedures at 50% coverage. Annual maximum benefit is $2,000 per person. Vision coverage is optional and available for $15/month. It includes one annual eye exam, $200 allowance for frames or contacts, and discounts on LASIK surgery.",
                "page": 7,
            },
            {
                "section": "Section 2.3 — FSA and HSA Accounts",
                "content": "Flexible Spending Account (FSA): Available with PPO plans. Maximum annual contribution is $3,050. Use-it-or-lose-it policy applies, with a $610 rollover grace amount. Health Savings Account (HSA): Available only with HDHP. Maximum annual contribution is $4,150 for individual, $8,300 for family. Company contributes $500 annually to employee HSA. HSA funds roll over indefinitely and are portable. HSA can be used for qualified medical expenses including deductibles, copays, prescriptions, and dental/vision costs.",
                "page": 8,
            },
            {
                "section": "Section 2.4 — Life Insurance",
                "content": "The company provides basic life insurance at 1x annual salary at no cost to the employee. Employees may purchase supplemental life insurance at 2x or 3x annual salary. Supplemental rates vary by age bracket. Accidental Death & Dismemberment (AD&D) insurance is included with basic life insurance. Beneficiary designations must be updated within 30 days of any qualifying life event.",
                "page": 9,
            },
            {
                "section": "Section 2.5 — Open Enrollment",
                "content": "Open enrollment occurs annually during the month of October. Changes made during open enrollment take effect on January 1st of the following year. Outside of open enrollment, changes to benefits are only permitted within 30 days of a qualifying life event (marriage, birth/adoption, divorce, loss of other coverage). Employees who do not make changes during open enrollment will be automatically re-enrolled in their current plan. HR will send enrollment reminders starting October 1st, with a final deadline of October 31st.",
                "page": 10,
            },
        ],
    },
    {
        "id": "policy-travel-001",
        "title": "Travel & Reimbursement Policy",
        "category": "reimbursement",
        "sections": [
            {
                "section": "Section 6.1 — Travel Authorization",
                "content": "All business travel must be pre-approved by the employee's direct manager and department head for trips exceeding $500 in estimated cost. Travel requests must be submitted at least 10 business days in advance via the travel portal. International travel requires additional approval from the VP of the department. Economy class is the standard for flights under 6 hours; business class may be approved for flights over 6 hours with VP approval.",
                "page": 15,
            },
            {
                "section": "Section 6.2 — Expense Reimbursement",
                "content": "Expense reports must be submitted within 30 days of travel completion. Receipts are required for all expenses exceeding $25. Per diem rates: Domestic travel — $75/day for meals, $200/night for lodging. International travel — $100/day for meals, $300/night for lodging (varies by city). Mileage reimbursement for personal vehicle use is $0.67 per mile. Reimbursements are processed within 10 business days of approved expense report submission.",
                "page": 16,
            },
        ],
    },
    {
        "id": "policy-conduct-001",
        "title": "Code of Conduct",
        "category": "compliance",
        "sections": [
            {
                "section": "Section 1.1 — Workplace Behavior",
                "content": "All employees are expected to maintain professional conduct at all times. The company maintains a zero-tolerance policy for harassment, discrimination, and bullying. Employees must treat colleagues, clients, and partners with respect and dignity. Violations of the code of conduct may result in disciplinary action up to and including termination. All complaints should be reported to HR or through the anonymous ethics hotline.",
                "page": 3,
            },
            {
                "section": "Section 1.2 — Remote Work Policy",
                "content": "Eligible employees may work remotely up to 3 days per week with manager approval. Remote work arrangements must be documented in writing and reviewed quarterly. Employees must maintain a dedicated workspace and reliable internet connection. Core collaboration hours are 10:00 AM to 3:00 PM in the employee's local time zone. Equipment for remote work (monitor, keyboard, headset) may be reimbursed up to $500 with manager approval.",
                "page": 4,
            },
            {
                "section": "Section 1.3 — Confidentiality",
                "content": "Employees must protect confidential company information at all times. Confidential information includes trade secrets, financial data, customer information, employee records, and strategic plans. Sharing confidential information with unauthorized parties is grounds for immediate termination. Upon separation from the company, all confidential materials must be returned. Non-disclosure obligations survive termination of employment for a period of 2 years.",
                "page": 5,
            },
        ],
    },
    {
        "id": "policy-onboarding-001",
        "title": "Onboarding Guide",
        "category": "onboarding",
        "sections": [
            {
                "section": "Section 8.1 — First Week Checklist",
                "content": "New employees must complete the following during their first week: 1) Complete I-9 and tax forms with HR. 2) Set up direct deposit for payroll. 3) Enroll in benefits (health, dental, vision, life insurance) within 30 days of start date. 4) Complete mandatory compliance training modules. 5) Obtain building access badge and parking permit. 6) Set up IT accounts (email, Slack, VPN, development tools). 7) Meet with assigned buddy/mentor. 8) Review and acknowledge the Employee Handbook.",
                "page": 20,
            },
            {
                "section": "Section 8.2 — Probation Period",
                "content": "All new employees are subject to a 90-day probation period. During probation, performance reviews are conducted at 30, 60, and 90 days. Either party may terminate employment during probation with 1 week notice. Upon successful completion of probation, employees receive full access to all company benefits and perks. Probation may be extended by up to 30 days if performance improvement is needed.",
                "page": 21,
            },
        ],
    },
    {
        "id": "policy-payroll-001",
        "title": "Payroll & Compensation Policy",
        "category": "payroll",
        "sections": [
            {
                "section": "Section 10.1 — Pay Schedule",
                "content": "Employees are paid on a bi-weekly basis, with pay dates falling on every other Friday. If a pay date falls on a holiday, payment will be issued on the preceding business day. Direct deposit is the default payment method. Pay stubs are available through the employee self-service portal. Any payroll discrepancies must be reported to the Payroll team within 5 business days of the pay date.",
                "page": 25,
            },
            {
                "section": "Section 10.2 — Overtime Policy",
                "content": "Non-exempt employees are eligible for overtime pay at 1.5x their regular hourly rate for hours worked beyond 40 in a workweek. Overtime must be pre-approved by the employee's manager. Exempt employees are not eligible for overtime but may receive compensatory time off at manager discretion. All hours must be accurately recorded in the time tracking system by end of day Friday each week.",
                "page": 26,
            },
        ],
    },
]

# ─── Sensitive Topics for Escalation ─────────────────────────
SENSITIVE_KEYWORDS = [
    "termination", "fired", "harassment", "discrimination", "lawsuit",
    "legal action", "complaint against", "hostile work", "sexual harassment",
    "retaliation", "whistleblower", "accommodation", "disability",
    "wrongful termination", "grievance",
]

# ─── Helper: Cosine Similarity with Stopword Filtering ───────
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "how", "i", "if", "in", "is", "it", "many", "may", "me", "my", "of",
    "on", "or", "our", "the", "this", "to", "what", "when", "where", "which",
    "who", "will", "with", "would", "you", "your",
}


def text_to_vector(text: str) -> Counter:
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOPWORDS and len(w) > 1]
    return Counter(words)


def cosine_similarity(v1: Counter, v2: Counter) -> float:
    intersection = set(v1.keys()) & set(v2.keys())
    numerator = sum(v1[x] * v2[x] for x in intersection)
    sum1 = sum(v1[x] ** 2 for x in v1.keys())
    sum2 = sum(v2[x] ** 2 for x in v2.keys())
    denominator = math.sqrt(sum1) * math.sqrt(sum2)
    if not denominator:
        return 0.0
    return numerator / denominator


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Split text into overlapping chunks by character count."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be > 0")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must satisfy 0 <= overlap < chunk_size")
    if not text.strip():
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = end - overlap
    return chunks


# ─── Initialize Vector Store with Sample Policies ────────────
def initialize_sample_policies():
    """Load sample policies into the vector store idempotently."""
    documents.clear()
    vector_store.clear()
    for policy in SAMPLE_POLICIES:
        doc_id = policy["id"]
        documents.append({
            "id": doc_id,
            "title": policy["title"],
            "category": policy["category"],
            "filename": f"{policy['title'].lower().replace(' ', '_')}.pdf",
            "upload_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "chunk_count": len(policy["sections"]),
            "status": "indexed",
            "type": "sample",
        })
        for i, section in enumerate(policy["sections"]):
            vector_store.append({
                "id": str(uuid.uuid4()),
                "document_id": doc_id,
                "chunk_index": i,
                "text": section["content"],
                "section": section["section"],
                "page": section.get("page"),
                "category": policy["category"],
                "title": policy["title"],
            })


# ─── RAG Retrieval ────────────────────────────────────────────
def retrieve_relevant_chunks(
    query: str,
    top_k: int = 5,
    category: Optional[str] = None,
    min_score: Optional[float] = None,
) -> List[Dict]:
    """Retrieve top-k relevant chunks passing similarity threshold."""
    if not vector_store:
        initialize_sample_policies()
    if top_k <= 0 or not query.strip():
        return []

    threshold = MIN_CITATION_SCORE if min_score is None else min_score
    query_vec = text_to_vector(query)
    if not query_vec:
        return []

    scored = []
    for chunk in vector_store:
        if category and chunk.get("category") != category:
            continue
        searchable = f"{chunk.get('title', '')} {chunk.get('section', '')} {chunk['text']}"
        chunk_vec = text_to_vector(searchable)
        score = cosine_similarity(query_vec, chunk_vec)
        if score >= threshold:
            scored.append((score, chunk))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {**chunk, "relevance_score": round(score, 4)}
        for score, chunk in scored[:top_k]
    ]


# ─── Detect Query Category ───────────────────────────────────
CATEGORY_KEYWORDS = {
    "leave": ["leave", "pto", "vacation", "sick", "casual", "parental", "maternity", "paternity", "bereavement", "time off", "days off", "absent", "holiday"],
    "benefits": ["benefits", "insurance", "health", "dental", "vision", "fsa", "hsa", "enrollment", "plan", "ppo", "hdhp", "coverage", "premium", "deductible", "copay", "life insurance"],
    "reimbursement": ["travel", "expense", "reimbursement", "per diem", "mileage", "flight", "hotel", "lodging", "receipt"],
    "compliance": ["conduct", "harassment", "remote", "work from home", "wfh", "confidential", "ethics", "behavior", "policy violation"],
    "onboarding": ["onboarding", "new hire", "first week", "probation", "orientation", "i-9", "badge", "mentor", "buddy"],
    "payroll": ["payroll", "salary", "pay", "overtime", "compensation", "pay stub", "direct deposit", "pay date", "pay schedule"],
}


def detect_category(query: str) -> Optional[str]:
    query_lower = query.lower()
    scores = {}
    for cat, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in query_lower)
        if score > 0:
            scores[cat] = score
    if scores:
        return max(scores, key=scores.get)
    return None


def is_sensitive(query: str) -> bool:
    query_lower = query.lower()
    return any(kw in query_lower for kw in SENSITIVE_KEYWORDS)


# ─── HRIS Agent Tools ────────────────────────────────────────
def tool_get_leave_balance(employee_id: str) -> Dict:
    emp = HRIS_EMPLOYEES.get(employee_id)
    if not emp:
        return {"error": f"Employee {employee_id} not found"}
    return {
        "employee": emp["name"],
        "department": emp["department"],
        "leave_balance": emp["leave_balance"],
        "as_of": time.strftime("%Y-%m-%d"),
    }


def tool_get_benefits_enrollment(employee_id: str) -> Dict:
    emp = HRIS_EMPLOYEES.get(employee_id)
    if not emp:
        return {"error": f"Employee {employee_id} not found"}
    return {
        "employee": emp["name"],
        "benefits": emp["benefits"],
        "as_of": time.strftime("%Y-%m-%d"),
    }


def tool_get_employee_info(employee_id: str) -> Dict:
    emp = HRIS_EMPLOYEES.get(employee_id)
    if not emp:
        return {"error": f"Employee {employee_id} not found"}
    return {
        "id": emp["id"],
        "name": emp["name"],
        "department": emp["department"],
        "role": emp["role"],
        "manager": emp["manager"],
        "join_date": emp["join_date"],
    }


AGENT_TOOLS = {
    "get_leave_balance": {
        "fn": tool_get_leave_balance,
        "description": "Fetch PTO/sick/parental leave balances for an employee",
        "trigger_keywords": ["balance", "remaining", "how many days", "days left", "leave balance"],
    },
    "get_benefits_enrollment": {
        "fn": tool_get_benefits_enrollment,
        "description": "Pull current health plan, dependents, FSA/HSA balances",
        "trigger_keywords": ["my plan", "enrolled", "fsa balance", "hsa balance", "current benefits", "what plan"],
    },
    "get_employee_info": {
        "fn": tool_get_employee_info,
        "description": "Get basic employee information (department, manager, join date)",
        "trigger_keywords": ["my manager", "my department", "when did i join", "employee info", "who is my"],
    },
}


def detect_tool_call(query: str) -> Optional[str]:
    query_lower = query.lower()
    for tool_name, tool_info in AGENT_TOOLS.items():
        if any(kw in query_lower for kw in tool_info["trigger_keywords"]):
            return tool_name
    return None


# ─── Generate Response ────────────────────────────────────────
def generate_response(
    query: str,
    chunks: List[Dict],
    tool_result: Optional[Dict] = None,
    tool_name: Optional[str] = None,
    employee_id: Optional[str] = None,
) -> Dict:
    """Generate a response combining RAG context and optional tool results."""

    citations = []
    context_parts = []

    for i, chunk in enumerate(chunks):
        citation = {
            "id": i + 1,
            "source": chunk.get("title", "Unknown"),
            "section": chunk.get("section", ""),
            "page": chunk.get("page"),
            "relevance": chunk.get("relevance_score", 0),
            "text": chunk["text"][:200] + "..." if len(chunk["text"]) > 200 else chunk["text"],
        }
        citations.append(citation)
        context_parts.append(f"[{i+1}] {chunk.get('section', '')}: {chunk['text']}")

    # Build answer from context
    answer_parts = []

    if tool_result and not tool_result.get("error"):
        if tool_name == "get_leave_balance":
            balances = tool_result["leave_balance"]
            answer_parts.append(
                f"Here are the current leave balances for **{tool_result['employee']}** "
                f"(as of {tool_result['as_of']}):\n\n"
                f"- **Casual Leave**: {balances['casual']} days remaining\n"
                f"- **Sick Leave**: {balances['sick']} days remaining\n"
                f"- **Earned Leave (PTO)**: {balances['earned']} days remaining\n"
                f"- **Parental Leave**: {balances['parental']} days available\n"
                f"- **Bereavement Leave**: {balances['bereavement']} days available"
            )
        elif tool_name == "get_benefits_enrollment":
            benefits = tool_result["benefits"]
            answer_parts.append(
                f"Here are the current benefits for **{tool_result['employee']}** "
                f"(as of {tool_result['as_of']}):\n\n"
                f"- **Health Plan**: {benefits['plan']}\n"
                f"- **Dependents Covered**: {benefits['dependents']}\n"
                f"- **Dental**: {'Enrolled' if benefits['dental'] else 'Not enrolled'}\n"
                f"- **Vision**: {'Enrolled' if benefits['vision'] else 'Not enrolled'}\n"
                f"- **FSA Balance**: ${benefits['fsa_balance']:,.2f}\n"
                f"- **HSA Balance**: ${benefits['hsa_balance']:,.2f}\n"
                f"- **Life Insurance**: {benefits['life_insurance']}\n"
                f"- **Enrollment Status**: {benefits['enrollment_status'].title()}"
            )
        elif tool_name == "get_employee_info":
            answer_parts.append(
                f"Employee information for **{tool_result['name']}**:\n\n"
                f"- **Employee ID**: {tool_result['id']}\n"
                f"- **Department**: {tool_result['department']}\n"
                f"- **Role**: {tool_result['role']}\n"
                f"- **Manager**: {tool_result['manager']}\n"
                f"- **Join Date**: {tool_result['join_date']}"
            )

    if chunks:
        if answer_parts:
            answer_parts.append("\n\n---\n\n**Relevant Policy Information:**\n")

        # Use the most relevant chunk to form the answer
        best_chunk = chunks[0]
        answer_parts.append(
            f"According to **{best_chunk.get('title', 'company policy')}**, "
            f"**{best_chunk.get('section', '')}** (Page {best_chunk.get('page', 'N/A')}):\n\n"
            f"> {best_chunk['text']}"
        )

        if len(chunks) > 1:
            answer_parts.append("\n\n**Additional related policy sections:**")
            for chunk in chunks[1:3]:
                answer_parts.append(
                    f"\n- **{chunk.get('section', '')}** ({chunk.get('title', '')}): "
                    f"{chunk['text'][:150]}..."
                )

    if not answer_parts:
        answer_parts.append(POLICY_NOT_FOUND_MESSAGE)

    answer = "\n".join(answer_parts)

    return {
        "answer": answer,
        "citations": citations,
        "tool_used": tool_name,
        "tool_result": tool_result if tool_result and not tool_result.get("error") else None,
    }


# ─── Pydantic Models ─────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    employee_id: Optional[str] = "EMP001"


class ChatResponse(BaseModel):
    session_id: str
    message: str
    answer: str
    citations: List[Dict[str, Any]]
    category: Optional[str]
    tool_used: Optional[str]
    tool_result: Optional[Dict[str, Any]]
    escalated: bool
    processing_time: float
    timestamp: str


class FeedbackRequest(BaseModel):
    session_id: str
    message_index: int
    rating: str  # "positive" or "negative"
    comment: Optional[str] = None


# ─── Routes ──────────────────────────────────────────────────
initialize_sample_policies()


@app.get("/")
async def root():
    return {
        "name": "Smart HR Policy Assistant API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "endpoints": {
            "chat": "POST /api/v1/chat",
            "documents": "GET /api/v1/documents",
            "upload": "POST /api/v1/documents/upload",
            "employees": "GET /api/v1/hris/employees",
            "analytics": "GET /api/v1/analytics",
            "health": "GET /api/v1/health",
        },
    }


@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "smart-hr-policy-assistant",
        "version": "1.0.0",
        "documents_loaded": len(documents),
        "chunks_indexed": len(vector_store),
    }


@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint — RAG retrieval + Agent tool calling."""
    start_time = time.time()

    session_id = request.session_id or str(uuid.uuid4())
    if session_id not in chat_sessions:
        chat_sessions[session_id] = []

    query = request.message.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Check for sensitive topics → escalate
    escalated = is_sensitive(query)
    if escalated:
        analytics["escalated"] += 1
        processing_time = round(time.time() - start_time, 3)
        escalation_response = {
            "session_id": session_id,
            "message": query,
            "answer": (
                "⚠️ **This topic requires human assistance.**\n\n"
                "Your question touches on a sensitive area that our policy assistant cannot handle automatically. "
                "I've flagged this for immediate review by an HR Business Partner.\n\n"
                "**What happens next:**\n"
                "- An HR representative will reach out to you within 4 business hours\n"
                "- Your conversation context has been securely shared with the HR team\n"
                "- If urgent, please contact HR directly at hr@company.com or ext. 2200\n\n"
                "Your privacy is protected — this conversation is confidential."
            ),
            "citations": [],
            "category": "escalation",
            "tool_used": "escalate_to_hr",
            "tool_result": None,
            "escalated": True,
            "processing_time": processing_time,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        chat_sessions[session_id].append({"role": "user", "content": query})
        chat_sessions[session_id].append({"role": "assistant", "content": escalation_response["answer"]})
        analytics["total_queries"] += 1
        return ChatResponse(**escalation_response)

    # Detect category
    category = detect_category(query)

    # Detect if agent tool is needed
    tool_name = detect_tool_call(query)
    tool_result = None
    if tool_name and request.employee_id:
        tool_fn = AGENT_TOOLS[tool_name]["fn"]
        tool_result = tool_fn(request.employee_id)

    # RAG retrieval
    chunks = retrieve_relevant_chunks(query, top_k=5, category=None)

    # Generate response
    response_data = generate_response(
        query=query,
        chunks=chunks,
        tool_result=tool_result,
        tool_name=tool_name,
        employee_id=request.employee_id,
    )

    processing_time = round(time.time() - start_time, 3)

    # Update analytics
    analytics["total_queries"] += 1
    analytics["resolved"] += 1
    analytics["total_response_time"] += processing_time
    analytics["avg_response_time"] = round(
        analytics["total_response_time"] / analytics["total_queries"], 3
    )
    if category:
        analytics["queries_by_category"][category] = analytics["queries_by_category"].get(category, 0) + 1

    # Store in session
    chat_sessions[session_id].append({"role": "user", "content": query})
    chat_sessions[session_id].append({
        "role": "assistant",
        "content": response_data["answer"],
        "citations": response_data["citations"],
    })

    return ChatResponse(
        session_id=session_id,
        message=query,
        answer=response_data["answer"],
        citations=response_data["citations"],
        category=category,
        tool_used=response_data.get("tool_used"),
        tool_result=response_data.get("tool_result"),
        escalated=False,
        processing_time=processing_time,
        timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
    )


@app.get("/api/v1/chat/{session_id}/history")
async def get_chat_history(session_id: str):
    """Get chat history for a session."""
    if session_id not in chat_sessions:
        return {"session_id": session_id, "messages": []}
    return {
        "session_id": session_id,
        "messages": chat_sessions[session_id],
    }


@app.post("/api/v1/chat/feedback")
async def submit_feedback(request: FeedbackRequest):
    """Submit feedback on a chat response."""
    if request.rating not in ("positive", "negative"):
        raise HTTPException(status_code=400, detail="rating must be 'positive' or 'negative'")
    if request.rating == "positive":
        analytics["feedback_positive"] += 1
    else:
        analytics["feedback_negative"] += 1
    return {"success": True, "message": "Feedback recorded. Thank you!"}


@app.post("/api/v1/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form("general"),
):
    """Upload a PDF document to the knowledge base."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    content = await file.read()

    # Extract text from PDF
    try:
        import io
        text = ""
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(io.BytesIO(content))
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n[Page {page_num + 1}]\n{page_text}"
        except ImportError:
            text = content.decode("utf-8", errors="ignore")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid or unreadable PDF: {exc}") from exc

        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}")

    # Chunk the text
    chunks = chunk_text(text, chunk_size=500, overlap=50)

    # Create document record
    doc_id = f"doc-{uuid.uuid4().hex[:8]}"
    documents.append({
        "id": doc_id,
        "title": file.filename.replace(".pdf", "").replace("_", " ").title(),
        "category": category,
        "filename": file.filename,
        "upload_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "chunk_count": len(chunks),
        "status": "indexed",
        "type": "uploaded",
        "size_bytes": len(content),
    })

    # Add chunks to vector store
    for i, chunk in enumerate(chunks):
        # Try to detect page number from chunk content
        page_match = re.search(r'\[Page (\d+)\]', chunk)
        page_num = int(page_match.group(1)) if page_match else None

        vector_store.append({
            "id": str(uuid.uuid4()),
            "document_id": doc_id,
            "chunk_index": i,
            "text": chunk,
            "section": f"Chunk {i + 1}",
            "page": page_num,
            "category": category,
            "title": file.filename.replace(".pdf", "").replace("_", " ").title(),
        })

    return {
        "success": True,
        "document": {
            "id": doc_id,
            "filename": file.filename,
            "category": category,
            "chunks_created": len(chunks),
            "status": "indexed",
        },
        "message": f"Document '{file.filename}' uploaded and indexed successfully with {len(chunks)} chunks.",
    }


@app.get("/api/v1/documents")
async def list_documents():
    """List all indexed documents."""
    return {
        "total": len(documents),
        "documents": documents,
    }


@app.delete("/api/v1/documents/{doc_id}")
async def delete_document(doc_id: str):
    """Remove a document and its chunks from the knowledge base."""
    global vector_store
    doc = next((d for d in documents if d["id"] == doc_id), None)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    documents.remove(doc)
    vector_store = [c for c in vector_store if c["document_id"] != doc_id]

    return {"success": True, "message": f"Document '{doc['title']}' removed from knowledge base."}


@app.get("/api/v1/hris/employees")
async def list_employees():
    """List available employees in the HRIS system."""
    return {
        "employees": [
            {"id": emp["id"], "name": emp["name"], "department": emp["department"], "role": emp["role"]}
            for emp in HRIS_EMPLOYEES.values()
        ]
    }


@app.get("/api/v1/hris/employees/{employee_id}")
async def get_employee(employee_id: str):
    """Get detailed employee information from HRIS."""
    emp = HRIS_EMPLOYEES.get(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp


@app.get("/api/v1/analytics")
async def get_analytics():
    """Get chatbot analytics and usage statistics."""
    total_feedback = analytics["feedback_positive"] + analytics["feedback_negative"]
    return {
        **analytics,
        "satisfaction_rate": round(
            analytics["feedback_positive"] / total_feedback * 100, 1
        ) if total_feedback > 0 else 0,
        "deflection_rate": round(
            analytics["resolved"] / analytics["total_queries"] * 100, 1
        ) if analytics["total_queries"] > 0 else 0,
        "documents_indexed": len(documents),
        "chunks_indexed": len(vector_store),
        "active_sessions": len(chat_sessions),
    }


@app.delete("/api/v1/analytics/reset")
async def reset_analytics():
    """Reset analytics counters."""
    analytics.update({
        "total_queries": 0,
        "queries_by_category": {},
        "avg_response_time": 0,
        "total_response_time": 0,
        "escalated": 0,
        "resolved": 0,
        "feedback_positive": 0,
        "feedback_negative": 0,
    })
    return {"success": True, "message": "Analytics reset"}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True, log_level="info")
