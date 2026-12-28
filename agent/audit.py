"""Append-only JSONL audit log.

Records the *decision* (classification, escalation, SLA risk, KB articles
used) without storing the ticket description or requester details, so the
log is safe to keep and review.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .models import TriageResult


def append_audit(path: str | Path, result: TriageResult) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "ticket_id": result.ticket.ticket_id,
        "intent": result.classification.intent,
        "category": result.classification.category,
        "priority": result.classification.priority,
        "confidence": result.classification.confidence,
        "escalate": result.escalation.escalate,
        "target_team": result.escalation.target_team,
        "sla_risk": result.sla.risk,
        "kb_articles": [h.title for h in result.kb_hits],
        "llm_used": result.llm_used,
    }
    audit_path = Path(path)
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
