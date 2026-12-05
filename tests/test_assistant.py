import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))

import main as assistant  # noqa: E402


class SmartHrPolicyAssistantTests(unittest.TestCase):
    def setUp(self) -> None:
        assistant.initialize_sample_policies()
        assistant.chat_sessions.clear()
        assistant.analytics.update({
            "total_queries": 0,
            "queries_by_category": {},
            "avg_response_time": 0,
            "total_response_time": 0,
            "escalated": 0,
            "resolved": 0,
            "feedback_positive": 0,
            "feedback_negative": 0,
        })

    def test_retrieval_accuracy_and_citation_threshold_gating(self) -> None:
        sick_hits = assistant.retrieve_relevant_chunks("How many sick days can I carry over?")
        self.assertTrue(sick_hits)
        self.assertIn("Sick Leave", sick_hits[0]["section"])
        self.assertGreaterEqual(sick_hits[0]["relevance_score"], assistant.MIN_CITATION_SCORE)

        travel_hits = assistant.retrieve_relevant_chunks("What is the per diem for international travel?")
        self.assertTrue(travel_hits)
        self.assertIn("Expense Reimbursement", travel_hits[0]["section"])

        # Out-of-policy query gated out by similarity threshold
        off_topic = assistant.retrieve_relevant_chunks("cryptocurrency mining rigs on Mars")
        self.assertEqual(off_topic, [])

        # Explicit high threshold filters out weak matches
        strict_hits = assistant.retrieve_relevant_chunks("sick leave", min_score=0.99)
        self.assertEqual(strict_hits, [])

    def test_not_found_in_policy_fallback_when_uncovered(self) -> None:
        with TestClient(assistant.app) as client:
            res = client.post(
                "/api/v1/chat",
                json={"message": "Can I expense cryptocurrency mining rigs on Mars?"},
            )
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertEqual(body["answer"], "Not found in policy")
            self.assertEqual(body["citations"], [])
            self.assertFalse(body["escalated"])

    def test_health_chat_hris_tool_and_escalation_endpoints(self) -> None:
        with TestClient(assistant.app) as client:
            health = client.get("/api/v1/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["status"], "healthy")
            self.assertEqual(health.json()["documents_loaded"], 6)
            self.assertGreater(health.json()["chunks_indexed"], 15)

            # Policy + HRIS tool call query
            leave_res = client.post(
                "/api/v1/chat",
                json={"message": "What is my current leave balance?", "employee_id": "EMP001"},
            )
            self.assertEqual(leave_res.status_code, 200)
            leave_body = leave_res.json()
            self.assertEqual(leave_body["tool_used"], "get_leave_balance")
            self.assertEqual(leave_body["tool_result"]["employee"], "Priya Sharma")
            self.assertTrue(leave_body["citations"])

            # Sensitive topic escalation
            esc_res = client.post(
                "/api/v1/chat",
                json={"message": "I want to report workplace harassment"},
            )
            self.assertEqual(esc_res.status_code, 200)
            self.assertTrue(esc_res.json()["escalated"])
            self.assertEqual(esc_res.json()["tool_used"], "escalate_to_hr")
            self.assertEqual(esc_res.json()["citations"], [])

            # Blank query rejected
            blank_res = client.post("/api/v1/chat", json={"message": "   "})
            self.assertEqual(blank_res.status_code, 400)

    def test_upload_validation_chunking_and_feedback(self) -> None:
        self.assertEqual(assistant.chunk_text("   "), [])
        with self.assertRaises(ValueError):
            assistant.chunk_text("hello", chunk_size=10, overlap=10)
        chunks = assistant.chunk_text("a" * 480, chunk_size=500, overlap=50)
        self.assertEqual(len(chunks), 1)

        with TestClient(assistant.app) as client:
            non_pdf = client.post(
                "/api/v1/documents/upload",
                files={"file": ("notes.txt", b"policy text", "text/plain")},
            )
            self.assertEqual(non_pdf.status_code, 400)

            bad_pdf = client.post(
                "/api/v1/documents/upload",
                files={"file": ("empty.pdf", b"   ", "application/pdf")},
            )
            self.assertEqual(bad_pdf.status_code, 400)

            bad_fb = client.post(
                "/api/v1/chat/feedback",
                json={"session_id": "s1", "message_index": 0, "rating": "invalid"},
            )
            self.assertEqual(bad_fb.status_code, 400)

            ok_fb = client.post(
                "/api/v1/chat/feedback",
                json={"session_id": "s1", "message_index": 0, "rating": "positive"},
            )
            self.assertEqual(ok_fb.status_code, 200)


if __name__ == "__main__":
    unittest.main()
