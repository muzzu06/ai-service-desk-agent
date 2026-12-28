import unittest

from agent.classifier import classify
from agent.models import Ticket


def ticket(subject, description="", **kw):
    return Ticket(subject=subject, description=description, **kw)


class ClassifierTests(unittest.TestCase):
    def test_password_reset_intent(self):
        c = classify(ticket("Locked out", "I forgot password and login failed"))
        self.assertEqual(c.intent, "password_reset")
        self.assertEqual(c.category, "Identity & Access")
        self.assertGreater(c.confidence, 0.4)

    def test_vpn_intent(self):
        c = classify(ticket("VPN keeps disconnecting", "remote access drops"))
        self.assertEqual(c.intent, "vpn_connectivity")

    def test_outlook_intent(self):
        c = classify(ticket("Outlook not receiving email", "mailbox disconnected"))
        self.assertEqual(c.intent, "email_outlook")

    def test_printer_intent(self):
        c = classify(ticket("Printer paper jam", "jobs stuck in print queue"))
        self.assertEqual(c.intent, "printer")

    def test_slow_pc_intent(self):
        c = classify(ticket("Laptop is slow", "freezing, high cpu, not responding"))
        self.assertEqual(c.intent, "slow_pc")

    def test_network_outage_is_p1(self):
        c = classify(ticket(
            "No internet for the entire office - urgent",
            "All users have no internet, nobody can work, this is urgent",
            affected_users=25))
        self.assertEqual(c.intent, "network_connectivity")
        self.assertEqual(c.priority, "P1")
        self.assertEqual(c.impact, "high")
        self.assertEqual(c.urgency, "high")

    def test_low_urgency_request_is_low_priority(self):
        c = classify(ticket("Software install request",
                            "Please install when you get time, no rush"))
        self.assertEqual(c.intent, "software_install")
        self.assertIn(c.priority, {"P3", "P4"})

    def test_security_incident_never_low_priority(self):
        c = classify(ticket("Suspicious email", "phishing, I clicked a link"))
        self.assertEqual(c.intent, "security_incident")
        self.assertIn(c.priority, {"P1", "P2"})

    def test_explicit_impact_urgency_override_inference(self):
        c = classify(ticket("Printer issue", "printer offline",
                            impact="high", urgency="high"))
        self.assertEqual(c.priority, "P1")

    def test_unknown_ticket_is_other_with_low_confidence(self):
        c = classify(ticket("Question about the cafeteria menu", "what is for lunch"))
        self.assertEqual(c.intent, "other")
        self.assertLess(c.confidence, 0.3)


if __name__ == "__main__":
    unittest.main()
