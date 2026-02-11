# Smart HR Policy Assistant

RAG + Agent powered internal HR chatbot that answers policy, leave, benefits, and reimbursement questions from company documents and HRIS data.

![Tech Stack](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat&logo=next.js&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=flat&logo=tailwind-css&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat&logo=typescript&logoColor=white)

## Features

- **RAG Pipeline** — Upload PDFs, chunk & embed, retrieve relevant policy sections with citations
- **Agent Tool Calling** — Fallback agent queries mock HRIS for real-time leave balances, benefits enrollment, and employee info
- **Citation Display** — Every answer includes clickable source references (document, section, page number, relevance score)
- **Sensitive Topic Escalation** — Automatically detects harassment, termination, and other sensitive queries and routes to human HR
- **PDF Upload** — Upload new policy documents that get chunked and indexed into the knowledge base
- **Analytics Dashboard** — Real-time metrics: query volume, category breakdown, response times, satisfaction rates, deflection rate
- **Multi-Employee Support** — Switch between employees to see personalized HRIS data
- **Feedback System** — Thumbs up/down on every response to track satisfaction
- **Modern Dark UI** — Beautiful chat interface with markdown rendering, typing indicators, and smooth animations

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Next.js Frontend                      │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │ Chat UI  │  │ PDF Upload   │  │ Analytics Dashboard│  │
│  └────┬─────┘  └──────┬───────┘  └────────┬──────────┘  │
│       │               │                    │             │
└───────┼───────────────┼────────────────────┼─────────────┘
        │               │                    │
        ▼               ▼                    ▼
┌─────────────────────────────────────────────────────────┐
│                   FastAPI Backend                         │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │ RAG Chain  │  │ Agent Tools  │  │ Document Mgmt   │  │
│  │ (Retrieve  │  │ (HRIS API)   │  │ (Upload/Chunk)  │  │
│  │  + Rank)   │  │              │  │                 │  │
│  └─────┬──────┘  └──────┬───────┘  └────────┬────────┘  │
│        │               │                    │            │
│  ┌─────▼───────────────▼────────────────────▼────────┐  │
│  │              In-Memory Vector Store                 │  │
│  │         (Policy Chunks + Embeddings)               │  │
│  └────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────┐  │
│  │              Mock HRIS Database                     │  │
│  │    (Employees, Leave Balances, Benefits)           │  │
│  └────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Next.js 16, React 19, TypeScript, Tailwind CSS v4 |
| **Backend** | FastAPI, Python 3.11, Pydantic v2 |
| **RAG** | Keyword-based cosine similarity (demo); swappable with OpenAI embeddings + Pinecone |
| **Agent** | Tool-calling pattern with HRIS mock API |
| **Icons** | Lucide React |
| **Markdown** | react-markdown |
| **Deployment** | Render (backend), Vercel/Netlify (frontend) |

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm or yarn

### 1. Backend

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The API will start at `http://localhost:8000`. Visit `/docs` for the interactive Swagger UI.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The app will start at `http://localhost:3000`.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/chat` | Send a message and get RAG + Agent response |
| `GET` | `/api/v1/chat/{session_id}/history` | Get chat history for a session |
| `POST` | `/api/v1/chat/feedback` | Submit thumbs up/down feedback |
| `POST` | `/api/v1/documents/upload` | Upload a PDF to the knowledge base |
| `GET` | `/api/v1/documents` | List all indexed documents |
| `DELETE` | `/api/v1/documents/{doc_id}` | Remove a document |
| `GET` | `/api/v1/hris/employees` | List mock HRIS employees |
| `GET` | `/api/v1/hris/employees/{id}` | Get employee details |
| `GET` | `/api/v1/analytics` | Get chatbot analytics |
| `GET` | `/api/v1/health` | Health check |

## Sample Queries

| Query | What Happens |
|-------|-------------|
| "How many sick days can I carry over?" | RAG retrieves Leave Policy §4.2 with citation |
| "What is my current leave balance?" | Agent calls `get_leave_balance` HRIS tool + RAG context |
| "What benefits am I enrolled in?" | Agent calls `get_benefits_enrollment` tool |
| "What's the per diem for international travel?" | RAG retrieves Travel Policy §6.2 |
| "I want to report harassment" | Escalated to human HR — sensitive topic detected |
| "When is open enrollment?" | RAG retrieves Benefits Guide §2.5 |

## Pre-loaded Policy Documents

The backend ships with 6 sample policy documents (20+ sections):

1. **Leave Policy** — Casual, sick, earned, parental, bereavement leave
2. **Employee Benefits Guide** — Health plans, dental, vision, FSA/HSA, life insurance, open enrollment
3. **Travel & Reimbursement Policy** — Authorization, expense reports, per diem rates
4. **Code of Conduct** — Workplace behavior, remote work, confidentiality
5. **Onboarding Guide** — First week checklist, probation period
6. **Payroll & Compensation** — Pay schedule, overtime policy

## Project Structure

```
smart-hr-policy-assistant/
├── backend/
│   ├── main.py                 # FastAPI app with RAG + Agent logic
│   ├── requirements.txt
│   ├── render.yaml             # Render deployment config
│   ├── .env.example
│   └── .streamlit/
├── frontend/
│   ├── app/
│   │   ├── page.tsx            # Main page with tab navigation
│   │   ├── layout.tsx          # Root layout
│   │   ├── globals.css         # Tailwind + custom styles
│   │   ├── config/
│   │   │   └── api.ts          # API endpoints + TypeScript interfaces
│   │   └── components/
│   │       ├── ChatPanel.tsx    # Chat UI with citations + feedback
│   │       ├── Sidebar.tsx      # Navigation, employee selector, doc list, PDF upload
│   │       └── AnalyticsPanel.tsx # Analytics dashboard
│   ├── package.json
│   ├── next.config.js
│   ├── tsconfig.json
│   └── postcss.config.mjs
├── docs/
│   └── USER_STORY.md           # Detailed user story
├── .gitignore
├── LICENSE
└── README.md
```

## Production Upgrades

To move from demo to production, swap in:

| Component | Demo | Production |
|-----------|------|-----------|
| Embeddings | Keyword cosine similarity | OpenAI `text-embedding-3-small` |
| Vector Store | In-memory list | Pinecone / Weaviate / ChromaDB |
| LLM | Template-based response | GPT-4o / Claude with structured output |
| HRIS | Mock in-memory data | BambooHR / Workday API integration |
| Auth | None | SSO / OAuth2 with employee ID mapping |
| Storage | In-memory | PostgreSQL + Redis |

## License

MIT
