"""Diagnostic checklists and intake questions per intent.

Checklists are the steps an L1 analyst works through *with* the user.
KB-article checklist items are merged in by the engine and de-duplicated.
"""
from __future__ import annotations

BASE_QUESTIONS = [
    "When did the issue start, and did anything change just before it (update, new device, password change)?",
    "Is it only you affected, or are colleagues seeing the same thing?",
    "What is the exact error message, if any? A screenshot helps.",
]

CHECKLISTS: dict[str, list[str]] = {
    "password_reset": [
        "Verify the requester's identity using the approved process before any reset",
        "Check account status in Active Directory / Entra ID: locked, disabled, or password expired?",
        "Check for stale saved credentials on phone/mail apps causing repeat lockouts",
        "Reset the password and force change at next sign-in if policy requires it",
        "Ask the user to sign in and confirm, then update saved passwords on all devices",
    ],
    "vpn_connectivity": [
        "Confirm the user can browse the internet without the VPN connected",
        "Note the exact VPN error code/message and the client name/version",
        "Check the user's password/MFA is working on another service (e.g. webmail)",
        "Restart the VPN client and retry; try a different network (mobile hotspot) to isolate ISP vs client",
        "Check whether other remote users are affected (possible gateway issue)",
    ],
    "email_outlook": [
        "Confirm whether webmail (Outlook on the web) works — separates mailbox from client issues",
        "Note the exact error and whether send, receive, or both are affected",
        "Check mailbox quota and any rules/filters moving mail",
        "Restart Outlook; try Outlook safe mode / a new profile if it keeps crashing",
        "Check Microsoft 365 service health before deep local troubleshooting",
    ],
    "printer": [
        "Confirm the printer is powered on, online, and has paper/toner",
        "Check whether other users can print to the same printer",
        "Clear stuck jobs from the print queue and restart the Print Spooler if needed",
        "Print a test page from the printer itself to separate device vs PC/driver",
        "Re-add the printer / reinstall the correct driver if the queue looks corrupt",
    ],
    "slow_pc": [
        "Ask what exactly is slow: startup, one app, or everything?",
        "Check Task Manager for high CPU/memory/disk and note the top process",
        "Check free disk space and pending Windows updates / restart required",
        "Restart the machine if it has not been restarted in days",
        "Check startup programs and recent software installs",
    ],
    "network_connectivity": [
        "Establish scope first: one device, one room, or the whole floor/office?",
        "Check physical layer: cable seated/link light, or Wi-Fi connected to the right SSID",
        "Run ipconfig and note IP/gateway/DNS; a 169.254.x.x address means DHCP failed",
        "Ping the gateway, then a public IP, then a hostname to isolate LAN vs internet vs DNS",
        "Try another device on the same cable/port to isolate device vs infrastructure",
    ],
    "software_install": [
        "Confirm the exact software, version, and business reason",
        "Check licensing/entitlement and manager approval if policy requires it",
        "Check admin rights and disk space on the device",
        "Install from the approved source only, then confirm the app launches with the user",
    ],
    "hardware_fault": [
        "Confirm the exact symptom and whether it follows the device or the user",
        "Swap in a known-good cable/peripheral to isolate the faulty part",
        "Check warranty/asset tag and record the serial number",
        "Raise a vendor/onsite ticket if it is a hardware failure under warranty",
    ],
    "security_incident": [
        "Do NOT ask the user to click anything else; note what was clicked/opened and when",
        "Preserve the suspicious email (headers) — do not delete it yet",
        "Check for signs of compromise: unknown sent mail, inbox rules, new MFA methods",
        "Escalate to Security immediately and follow the incident process",
        "Reset credentials / revoke sessions only as directed by Security",
    ],
    "access_request": [
        "Confirm what access is needed, for whom, and the business justification",
        "Get the resource owner's / manager's approval before granting access",
        "Apply least privilege: grant only the level requested (read vs modify)",
        "Confirm with the user that access works, and record the approval on the ticket",
    ],
    "other": [
        "Clarify the symptom in the user's own words and what they were trying to do",
        "Establish scope and impact: who is affected and what work is blocked?",
        "Check for recent changes and exact error messages",
        "Search the knowledge base before escalating",
    ],
}

INTENT_QUESTIONS: dict[str, list[str]] = {
    "password_reset": ["Are you locked out on one device or everywhere, including webmail?"],
    "vpn_connectivity": ["What error does the VPN client show, and does normal internet work without VPN?"],
    "email_outlook": ["Does Outlook on the web work, and is it sending, receiving, or both that fail?"],
    "printer": ["Can colleagues print to the same printer, and is there an error on its display?"],
    "slow_pc": ["Is everything slow or one application, and when was the PC last restarted?"],
    "network_connectivity": ["Are colleagues near you affected too, and are you on Wi-Fi or cable?"],
    "security_incident": ["What exactly did you click or open, and at what time? Please do not click anything else."],
}


_STOP = {"the", "and", "with", "for", "that", "this", "from", "are", "user"}


def _tokens(text: str) -> set[str]:
    return {w for w in (t.strip(".,;:()") for t in text.lower().split())
            if len(w) > 2 and w not in _STOP}


def build_checklist(intent: str, kb_checklists: list[list[str]]) -> list[str]:
    """Merge KB steps with the intent checklist, dropping near-duplicates.

    KB wording and the built-in checklist often say the same step slightly
    differently, so de-duplication uses token-overlap (Jaccard) rather than
    exact string matching.
    """
    merged: list[str] = []
    merged_tokens: list[set[str]] = []
    for source in [*kb_checklists, CHECKLISTS.get(intent, CHECKLISTS["other"])]:
        for item in source:
            tokens = _tokens(item)
            duplicate = any(
                len(tokens & kept) / max(1, len(tokens | kept)) > 0.22
                for kept in merged_tokens
            )
            if not duplicate:
                merged.append(item)
                merged_tokens.append(tokens)
    return merged


def questions_for(intent: str) -> list[str]:
    return INTENT_QUESTIONS.get(intent, []) + BASE_QUESTIONS
