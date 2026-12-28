"""Escalation decision rules.

The agent *recommends* escalation; a human analyst always makes the final
call. Reasons are returned with the decision so the recommendation can be
audited on the ticket.
"""
from __future__ import annotations

from .models import Classification, Escalation, Ticket

TEAM_BY_INTENT = {
    "password_reset": "Identity & Access (L2)",
    "access_request": "Identity & Access (L2)",
    "vpn_connectivity": "Network (L2)",
    "network_connectivity": "Network (L2)",
    "email_outlook": "Microsoft 365 Admin (L2)",
    "printer": "Desktop Support (L2)",
    "slow_pc": "Desktop Support (L2)",
    "hardware_fault": "Desktop Support (L2) / Vendor",
    "software_install": "Desktop Support (L2)",
    "security_incident": "Security Team",
    "other": "Service Desk Lead",
}


def decide(ticket: Ticket, classification: Classification) -> Escalation:
    reasons: list[str] = []
    text = ticket.text.lower()

    if classification.intent == "security_incident":
        reasons.append("possible security incident — Security must assess before L1 changes anything")
    if classification.priority == "P1":
        reasons.append("P1 priority (high impact + high urgency)")
    if classification.impact == "high" and ticket.affected_users >= 10:
        reasons.append(f"{ticket.affected_users} users affected — likely infrastructure, not one device")
    if any(p in text for p in ("server down", "production down", "data loss", "lost data")):
        reasons.append("possible server/data-loss impact beyond L1 scope")
    if classification.confidence < 0.3 and classification.intent == "other":
        reasons.append("low classification confidence — needs human triage")
    if any(p in text for p in ("still not working", "third time", "again and again", "escalate")):
        reasons.append("repeat/unresolved issue reported by the user")

    escalate = bool(reasons)
    return Escalation(
        escalate=escalate,
        target_team=TEAM_BY_INTENT.get(classification.intent) if escalate else None,
        reasons=reasons,
    )
