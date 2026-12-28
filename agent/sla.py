"""SLA risk estimation.

Targets are illustrative L1 defaults (response / resolution, wall-clock
hours). Real service desks usually measure business hours and pause the
clock while waiting on the user -- that is listed as a limitation in the
README rather than silently approximated here.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .models import SLARisk, Ticket

# priority -> (response_hours, resolution_hours)
TARGETS = {
    "P1": (0.25, 4.0),
    "P2": (1.0, 8.0),
    "P3": (4.0, 24.0),
    "P4": (8.0, 72.0),
}


def assess(ticket: Ticket, priority: str, now: datetime | None = None) -> SLARisk:
    response_h, resolution_h = TARGETS[priority]
    created = ticket.created_dt
    if created is None:
        return SLARisk(priority, response_h, resolution_h, None, "unknown",
                       "no created_at on ticket; SLA age cannot be calculated")
    now = now or datetime.now(timezone.utc)
    age_h = max(0.0, (now - created).total_seconds() / 3600)
    fraction = age_h / resolution_h
    if fraction >= 1.0:
        risk, note = "breached", f"age {age_h:.1f}h exceeds {resolution_h:g}h resolution target"
    elif fraction >= 0.8:
        risk, note = "high", f"{age_h:.1f}h of {resolution_h:g}h resolution target used"
    elif fraction >= 0.5:
        risk, note = "medium", f"{age_h:.1f}h of {resolution_h:g}h resolution target used"
    else:
        risk, note = "low", f"{age_h:.1f}h of {resolution_h:g}h resolution target used"
    return SLARisk(priority, response_h, resolution_h, round(age_h, 2), risk, note)
