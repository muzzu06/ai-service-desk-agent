"""Rule-based intent / category / priority classification.

Transparent keyword scoring is deliberate for an L1 copilot: a service-desk
analyst can see *why* a ticket was labelled, and the rules are easy to audit
and extend. Confidence is a normalised rule score, not a calibrated
probability -- the README says so explicitly.
"""
from __future__ import annotations

import re

from .models import Classification, Ticket

# intent -> (category, {phrase: weight})
RULES: dict[str, tuple[str, dict[str, int]]] = {
    "password_reset": ("Identity & Access", {
        "password": 3, "forgot password": 5, "reset password": 5,
        "locked out": 5, "account locked": 5, "lockout": 4,
        "cannot sign in": 3, "can't sign in": 3, "login failed": 3,
        "mfa": 3, "authenticator": 3, "otp": 2,
    }),
    "vpn_connectivity": ("Network", {
        "vpn": 5, "remote access": 3, "anyconnect": 4, "globalprotect": 4,
        "forticlient": 4, "tunnel": 2, "work from home": 1,
    }),
    "email_outlook": ("Email & Collaboration", {
        "outlook": 5, "email": 3, "mailbox": 4, "teams": 3, "onedrive": 3,
        "microsoft 365": 3, "m365": 3, "office 365": 3, "calendar invite": 2,
        "not receiving mail": 5, "pst": 3, "ost": 3,
    }),
    "printer": ("Printing", {
        "printer": 5, "printing": 4, "print queue": 4, "paper jam": 4,
        "toner": 3, "scanner": 2, "spooler": 4,
    }),
    "slow_pc": ("Endpoint", {
        "slow": 4, "freezing": 4, "hangs": 3, "not responding": 3,
        "takes forever": 3, "high cpu": 4, "disk full": 4, "blue screen": 4,
        "bsod": 4, "laptop is slow": 5, "pc is slow": 5,
    }),
    "network_connectivity": ("Network", {
        "no internet": 5, "internet down": 5, "network down": 5,
        "wi-fi": 4, "wifi": 4, "ethernet": 3, "dns": 3, "dhcp": 3,
        "cannot connect": 3, "connection drops": 3, "lan": 2,
    }),
    "software_install": ("Software", {
        "install": 4, "installation": 4, "software request": 4,
        "licence": 2, "license": 2, "upgrade": 2, "uninstall": 3,
    }),
    "hardware_fault": ("Hardware", {
        "monitor": 3, "keyboard": 3, "mouse": 2, "battery": 3,
        "charger": 3, "screen cracked": 4, "hard disk": 3, "ram": 2,
        "docking station": 3, "headset": 2,
    }),
    "security_incident": ("Security", {
        "phishing": 6, "suspicious email": 5, "compromised": 6,
        "ransomware": 8, "malware": 6, "virus": 4, "hacked": 6,
        "clicked a link": 4, "suspicious login": 6,
    }),
    "access_request": ("Identity & Access", {
        "access request": 5, "need access": 4, "permission": 3,
        "shared folder": 3, "new joiner": 3, "onboarding": 3,
        "create account": 4, "disable account": 4,
    }),
}

HIGH_IMPACT_PHRASES = [
    "entire office", "whole office", "all users", "everyone", "department",
    "whole team", "entire team", "floor", "branch", "server down",
    "production down", "pos down", "billing stopped",
]
HIGH_URGENCY_PHRASES = [
    "urgent", "asap", "immediately", "cannot work", "can't work",
    "blocked", "deadline", "meeting in", "client waiting", "critical",
]
LOW_URGENCY_PHRASES = [
    "when you get time", "no rush", "not urgent", "whenever possible",
    "next week",
]

# ITIL-style impact x urgency matrix.
PRIORITY_MATRIX = {
    ("high", "high"): "P1", ("high", "medium"): "P2", ("high", "low"): "P3",
    ("medium", "high"): "P2", ("medium", "medium"): "P3", ("medium", "low"): "P3",
    ("low", "high"): "P3", ("low", "medium"): "P3", ("low", "low"): "P4",
}


def _contains(text: str, phrase: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text) is not None


def classify(ticket: Ticket) -> Classification:
    subject = ticket.subject.lower()
    body = ticket.description.lower()

    scores: dict[str, int] = {}
    signals: dict[str, list[str]] = {}
    for intent, (_category, phrases) in RULES.items():
        total, matched = 0, []
        for phrase, weight in phrases.items():
            if _contains(subject, phrase):
                total += weight * 2  # subject terms are the strongest signal
                matched.append(phrase)
            elif _contains(body, phrase):
                total += weight
                matched.append(phrase)
        if total:
            scores[intent], signals[intent] = total, matched

    if scores:
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        intent, top = ranked[0]
        runner_up = ranked[1][1] if len(ranked) > 1 else 0
        category = RULES[intent][0]
        confidence = round(top / (top + runner_up + 2), 2)
        matched_signals = signals[intent]
    else:
        intent, category, confidence, matched_signals = "other", "General", 0.2, []

    impact = ticket.impact or _infer_impact(ticket)
    urgency = ticket.urgency or _infer_urgency(ticket)
    priority = PRIORITY_MATRIX[(impact, urgency)]
    # Security incidents are never left at the bottom of the queue.
    if intent == "security_incident" and priority in {"P3", "P4"}:
        priority = "P2"

    return Classification(
        intent=intent, category=category, priority=priority,
        impact=impact, urgency=urgency, confidence=confidence,
        matched_signals=matched_signals,
    )


def _infer_impact(ticket: Ticket) -> str:
    text = ticket.text.lower()
    if ticket.affected_users >= 10 or any(_contains(text, p) for p in HIGH_IMPACT_PHRASES):
        return "high"
    if ticket.affected_users >= 3:
        return "medium"
    return "low"


def _infer_urgency(ticket: Ticket) -> str:
    text = ticket.text.lower()
    if any(_contains(text, p) for p in LOW_URGENCY_PHRASES):
        return "low"
    if any(_contains(text, p) for p in HIGH_URGENCY_PHRASES):
        return "high"
    return "medium"
