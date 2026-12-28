"""Command-line interface.

Examples:
  python3 -m agent triage --subject "VPN keeps disconnecting" \
      --description "Error 809, internet works without VPN"
  python3 -m agent triage --ticket examples/sample_tickets.json --format json
  python3 -m agent batch --input examples/sample_tickets.json
  python3 -m agent search-kb "outlook not receiving email"
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .engine import ServiceDeskAgent
from .kb import KnowledgeBase
from .models import Ticket, TriageResult


def _load_tickets(path: str) -> list[Ticket]:
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    data = json.loads(raw)
    if isinstance(data, dict) and "tickets" in data:
        data = data["tickets"]
    if isinstance(data, dict):
        data = [data]
    return [Ticket.from_dict(item) for item in data]


def format_text(result: TriageResult) -> str:
    c, e, s = result.classification, result.escalation, result.sla
    lines = [
        f"Ticket {result.ticket.ticket_id}: {result.ticket.subject}",
        f"  Intent: {c.intent}  Category: {c.category}  Priority: {c.priority} "
        f"(impact={c.impact}, urgency={c.urgency}, confidence={c.confidence:.2f})",
        f"  Matched signals: {', '.join(c.matched_signals) or 'none'}",
        f"  SLA risk: {s.risk} — {s.note}",
        f"  Escalation: {'YES -> ' + str(e.target_team) if e.escalate else 'no (handle at L1)'}",
    ]
    lines += [f"    - {r}" for r in e.reasons]
    lines.append("  Knowledge base:")
    if result.kb_hits:
        lines += [f"    - [{h.score:.2f}] {h.title}" for h in result.kb_hits]
    else:
        lines.append("    - no relevant article found")
    lines.append("  Diagnostic checklist:")
    lines += [f"    [ ] {item}" for item in result.checklist]
    lines.append("  Questions for the user:")
    lines += [f"    - {q}" for q in result.questions_for_user]
    lines += ["", "  Draft reply (human review required):", ""]
    lines += [f"    {line}" if line else "" for line in result.draft_reply.splitlines()]
    lines += ["", f"  Mode: {result.llm_note}"]
    return "\n".join(lines)


def _agent(args: argparse.Namespace) -> ServiceDeskAgent:
    now = datetime.fromisoformat(args.now.replace("Z", "+00:00")) if getattr(args, "now", None) else None
    return ServiceDeskAgent(kb_dir=args.kb_dir, audit_log=args.audit_log,
                            use_llm=args.use_llm, now=now)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent", description="AI Service Desk Agent — L1 triage copilot")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--kb-dir", default=None, help="knowledge-base folder (default: ./kb)")
        p.add_argument("--audit-log", default=None, help="append decisions to this JSONL file")
        p.add_argument("--use-llm", action="store_true",
                       help="polish draft reply via OpenAI-compatible API (needs OPENAI_API_KEY)")
        p.add_argument("--now", default=None, help="ISO timestamp to use as 'now' (reproducible SLA demos)")
        p.add_argument("--format", choices=["text", "json"], default="text")

    triage = sub.add_parser("triage", help="triage one ticket (JSON file/stdin or CLI fields)")
    triage.add_argument("--ticket", default=None, help="JSON file path, or - for stdin")
    triage.add_argument("--subject")
    triage.add_argument("--description", default="")
    triage.add_argument("--ticket-id", default="TICKET-001")
    triage.add_argument("--requester", default="end-user")
    triage.add_argument("--channel", default="email")
    triage.add_argument("--impact", choices=["low", "medium", "high"])
    triage.add_argument("--urgency", choices=["low", "medium", "high"])
    triage.add_argument("--affected-users", type=int, default=1)
    triage.add_argument("--created-at", default=None)
    common(triage)

    batch = sub.add_parser("batch", help="triage every ticket in a JSON file")
    batch.add_argument("--input", required=True)
    common(batch)

    search = sub.add_parser("search-kb", help="search the knowledge base")
    search.add_argument("query")
    search.add_argument("--kb-dir", default=None)
    search.add_argument("--top-k", type=int, default=3)

    args = parser.parse_args(argv)

    if args.command == "search-kb":
        from .engine import DEFAULT_KB_DIR
        kb = KnowledgeBase(args.kb_dir or DEFAULT_KB_DIR)
        hits = kb.search(args.query, top_k=args.top_k)
        if not hits:
            print("No relevant article found.")
            return 0
        for hit in hits:
            print(f"[{hit.score:.2f}] {hit.title}  ({hit.path})")
            if hit.snippet:
                print(f"       {hit.snippet}")
        return 0

    agent = _agent(args)
    if args.command == "triage":
        if args.ticket:
            tickets = _load_tickets(args.ticket)[:1]
        elif args.subject:
            tickets = [Ticket(subject=args.subject, description=args.description,
                              ticket_id=args.ticket_id, requester=args.requester,
                              channel=args.channel, impact=args.impact,
                              urgency=args.urgency, affected_users=args.affected_users,
                              created_at=args.created_at)]
        else:
            parser.error("triage needs --ticket FILE or --subject TEXT")
        result = agent.triage(tickets[0])
        print(json.dumps(result.to_dict(), indent=2) if args.format == "json"
              else format_text(result))
        return 0

    # batch
    results = [agent.triage(t) for t in _load_tickets(args.input)]
    if args.format == "json":
        print(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        for result in results:
            print(format_text(result))
            print("\n" + "=" * 72 + "\n")
        escalations = sum(1 for r in results if r.escalation.escalate)
        print(f"Summary: {len(results)} tickets triaged, {escalations} recommended for escalation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
