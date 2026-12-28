"""Data models for the AI Service Desk Agent.

Stdlib-only dataclasses. No ticket data leaves the machine unless the
optional LLM polish step is explicitly enabled by the operator.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


@dataclass
class Ticket:
    """A single service-desk ticket as supplied by JSON or the CLI."""

    subject: str
    description: str = ""
    ticket_id: str = "TICKET-001"
    requester: str = "end-user"
    channel: str = "email"  # email | phone | chat | walk-in | portal
    impact: str | None = None  # low | medium | high (optional, inferred if absent)
    urgency: str | None = None  # low | medium | high
    affected_users: int = 1
    created_at: str | None = None  # ISO-8601, e.g. 2026-12-28T09:00:00+05:30

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Ticket":
        if not isinstance(data, dict):
            raise ValueError("ticket must be a JSON object")
        subject = str(data.get("subject", "")).strip()
        if not subject:
            raise ValueError("ticket.subject is required")
        affected = data.get("affected_users", 1)
        try:
            affected = max(1, int(affected))
        except (TypeError, ValueError):
            affected = 1
        return cls(
            subject=subject,
            description=str(data.get("description", "")).strip(),
            ticket_id=str(data.get("ticket_id") or data.get("id") or "TICKET-001"),
            requester=str(data.get("requester") or "end-user"),
            channel=str(data.get("channel") or "email"),
            impact=_normalise_level(data.get("impact")),
            urgency=_normalise_level(data.get("urgency")),
            affected_users=affected,
            created_at=data.get("created_at"),
        )

    @property
    def text(self) -> str:
        return f"{self.subject}\n{self.description}".strip()

    @property
    def created_dt(self) -> datetime | None:
        return _parse_dt(self.created_at)


def _normalise_level(value: Any) -> str | None:
    if value is None:
        return None
    level = str(value).strip().lower()
    return level if level in {"low", "medium", "high"} else None


@dataclass
class Classification:
    intent: str
    category: str
    priority: str  # P1 (highest) .. P4 (lowest)
    impact: str
    urgency: str
    confidence: float  # 0.0 - 1.0, rule-score based, not a probability
    matched_signals: list[str] = field(default_factory=list)


@dataclass
class KBHit:
    title: str
    path: str
    score: float
    snippet: str
    checklist: list[str] = field(default_factory=list)


@dataclass
class Escalation:
    escalate: bool
    target_team: str | None
    reasons: list[str] = field(default_factory=list)


@dataclass
class SLARisk:
    priority: str
    response_target_hours: float
    resolution_target_hours: float
    age_hours: float | None
    risk: str  # low | medium | high | breached | unknown
    note: str


@dataclass
class TriageResult:
    ticket: Ticket
    classification: Classification
    kb_hits: list[KBHit]
    checklist: list[str]
    questions_for_user: list[str]
    escalation: Escalation
    sla: SLARisk
    draft_reply: str
    llm_used: bool = False
    llm_note: str = "offline rule-based mode"

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticket": asdict(self.ticket),
            "classification": asdict(self.classification),
            "kb_hits": [asdict(h) for h in self.kb_hits],
            "checklist": self.checklist,
            "questions_for_user": self.questions_for_user,
            "escalation": asdict(self.escalation),
            "sla": asdict(self.sla),
            "draft_reply": self.draft_reply,
            "llm_used": self.llm_used,
            "llm_note": self.llm_note,
        }
