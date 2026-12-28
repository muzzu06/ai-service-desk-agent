"""Draft end-user reply generation (template-based, human-reviewed).

The draft never promises a fix time, never asks for a password, and always
asks the intake questions an L1 analyst needs. A human edits and sends it.
"""
from __future__ import annotations

from .models import Classification, Escalation, Ticket

OPENERS = {
    "password_reset": "Sorry you're locked out — let's get you back in safely.",
    "vpn_connectivity": "Sorry the VPN is giving you trouble while working remotely.",
    "email_outlook": "Sorry Outlook/email isn't behaving — we'll sort it out.",
    "printer": "Sorry printing is stuck — let's clear it.",
    "slow_pc": "Sorry your PC is running slowly — we'll find what's dragging it down.",
    "network_connectivity": "Sorry about the connectivity trouble.",
    "security_incident": "Thank you for reporting this quickly — please don't click anything else in that message.",
    "access_request": "Thanks for the access request — we'll process it through the approval route.",
}


def draft_reply(ticket: Ticket, classification: Classification,
                escalation: Escalation, questions: list[str]) -> str:
    opener = OPENERS.get(classification.intent,
                         "Thanks for raising this — we've logged your ticket.")
    lines = [
        "Hi,",
        "",
        opener,
        f"Your ticket {ticket.ticket_id} is logged as {classification.priority} "
        f"({classification.category}).",
    ]
    if escalation.escalate:
        lines.append(
            f"Because of the impact, I'm escalating this to our "
            f"{escalation.target_team} team and will keep you updated here."
        )
    if questions:
        lines += ["", "To help us fix this faster, could you confirm:"]
        lines += [f"  {i}. {q}" for i, q in enumerate(questions[:3], 1)]
    lines += [
        "",
        "Please reply on this ticket thread rather than opening a new one, "
        "and never share your password with anyone, including IT.",
        "",
        "Thanks,",
        "IT Service Desk",
    ]
    return "\n".join(lines)
