"""AI Service Desk Agent — an offline-first L1 triage copilot."""
from .engine import ServiceDeskAgent
from .models import Ticket, TriageResult

__all__ = ["ServiceDeskAgent", "Ticket", "TriageResult"]
__version__ = "1.0.0"
