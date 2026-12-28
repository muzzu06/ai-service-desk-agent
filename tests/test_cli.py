import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from agent.cli import main

SAMPLES = Path(__file__).resolve().parent.parent / "examples" / "sample_tickets.json"


def run_cli(argv):
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = main(argv)
    return code, buffer.getvalue()


class CLITests(unittest.TestCase):
    def test_triage_from_cli_fields_text(self):
        code, out = run_cli(["triage", "--subject", "VPN keeps disconnecting",
                             "--description", "error, internet works without VPN"])
        self.assertEqual(code, 0)
        self.assertIn("vpn_connectivity", out)
        self.assertIn("Diagnostic checklist", out)

    def test_triage_json_output_parses(self):
        code, out = run_cli(["triage", "--subject", "Outlook not receiving email",
                             "--format", "json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["classification"]["intent"], "email_outlook")

    def test_batch_over_sample_tickets(self):
        code, out = run_cli(["batch", "--input", str(SAMPLES),
                             "--now", "2026-12-28T11:30:00+05:30"])
        self.assertEqual(code, 0)
        self.assertIn("8 tickets triaged", out)

    def test_search_kb(self):
        code, out = run_cli(["search-kb", "slow pc high cpu freezing"])
        self.assertEqual(code, 0)
        self.assertIn("Slow PC", out)


if __name__ == "__main__":
    unittest.main()
