import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from agent import llm
from agent.engine import ServiceDeskAgent
from agent.models import Ticket
from agent.sla import assess

NOW = datetime(2026, 12, 28, 6, 0, tzinfo=timezone.utc)  # 11:30 IST


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.agent = ServiceDeskAgent(now=NOW)

    def test_full_triage_of_vpn_ticket(self):
        result = self.agent.triage(Ticket(
            subject="VPN keeps disconnecting",
            description="Internet works without VPN, error shown, I am blocked",
            ticket_id="INC-1", created_at="2026-12-28T09:00:00+05:30"))
        self.assertEqual(result.classification.intent, "vpn_connectivity")
        self.assertTrue(result.kb_hits)
        self.assertIn("VPN", result.kb_hits[0].title)
        self.assertTrue(result.checklist)
        self.assertIn("INC-1", result.draft_reply)
        self.assertIn("never share your password", result.draft_reply)
        self.assertFalse(result.llm_used)  # offline by default

    def test_office_outage_escalates_to_network(self):
        result = self.agent.triage(Ticket(
            subject="No internet for the entire office - urgent",
            description="All users, network down, nobody can work, urgent",
            affected_users=25))
        self.assertTrue(result.escalation.escalate)
        self.assertIn("Network", result.escalation.target_team)
        self.assertTrue(result.escalation.reasons)

    def test_phishing_escalates_to_security(self):
        result = self.agent.triage(Ticket(
            subject="Suspicious email", description="phishing, I clicked a link"))
        self.assertTrue(result.escalation.escalate)
        self.assertEqual(result.escalation.target_team, "Security Team")
        self.assertIn("don't click", result.draft_reply)

    def test_routine_ticket_stays_at_l1(self):
        result = self.agent.triage(Ticket(
            subject="Software install request",
            description="Please install the PDF editor, no rush"))
        self.assertFalse(result.escalation.escalate)

    def test_result_is_json_serialisable(self):
        result = self.agent.triage_dict({"subject": "Printer offline",
                                         "description": "printer paper jam"})
        json.dumps(result.to_dict())  # must not raise

    def test_ticket_requires_subject(self):
        with self.assertRaises(ValueError):
            Ticket.from_dict({"description": "no subject here"})

    def test_audit_log_writes_decision_without_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "audit.jsonl"
            agent = ServiceDeskAgent(audit_log=log, now=NOW)
            agent.triage(Ticket(subject="VPN down", description="secret detail xyz",
                                ticket_id="INC-9"))
            lines = log.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 1)
            record = json.loads(lines[0])
            self.assertEqual(record["ticket_id"], "INC-9")
            self.assertNotIn("secret detail", lines[0])


class SLATests(unittest.TestCase):
    def test_fresh_p3_is_low_risk(self):
        t = Ticket(subject="x", created_at="2026-12-28T11:00:00+05:30")
        self.assertEqual(assess(t, "P3", now=NOW).risk, "low")

    def test_old_p1_is_breached(self):
        t = Ticket(subject="x", created_at="2026-12-27T09:00:00+05:30")
        self.assertEqual(assess(t, "P1", now=NOW).risk, "breached")

    def test_missing_created_at_is_unknown(self):
        self.assertEqual(assess(Ticket(subject="x"), "P2", now=NOW).risk, "unknown")


class LLMTests(unittest.TestCase):
    def test_no_api_key_falls_back_to_draft(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            text, used, note = llm.polish_reply("draft reply", "context")
        self.assertEqual(text, "draft reply")
        self.assertFalse(used)
        self.assertIn("OPENAI_API_KEY", note)


if __name__ == "__main__":
    unittest.main()
