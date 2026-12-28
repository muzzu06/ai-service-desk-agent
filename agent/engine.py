"""The triage pipeline: classify -> retrieve -> checklist -> escalate -> reply."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from . import checklists, classifier, escalation as escalation_mod, llm, reply, sla
from .audit import append_audit
from .kb import KnowledgeBase
from .models import Ticket, TriageResult

DEFAULT_KB_DIR = Path(__file__).resolve().parent.parent / "kb"


class ServiceDeskAgent:
    def __init__(self, kb_dir: str | Path | None = None,
                 audit_log: str | Path | None = None,
                 use_llm: bool = False,
                 now: datetime | None = None):
        self.kb = KnowledgeBase(kb_dir or DEFAULT_KB_DIR)
        self.audit_log = audit_log
        self.use_llm = use_llm
        self.now = now  # injectable clock for tests / reproducible demos

    def triage(self, ticket: Ticket) -> TriageResult:
        classification = classifier.classify(ticket)
        hits = self.kb.search(ticket.text, top_k=3)
        # Only merge checklist steps from a reasonably relevant article.
        strong_hits = [h for h in hits if h.score >= 0.08]
        checklist = checklists.build_checklist(
            classification.intent, [h.checklist for h in strong_hits[:1]])
        questions = checklists.questions_for(classification.intent)
        escalation = escalation_mod.decide(ticket, classification)
        sla_risk = sla.assess(ticket, classification.priority, now=self.now)
        draft = reply.draft_reply(ticket, classification, escalation, questions)

        llm_used, llm_note = False, "offline rule-based mode"
        if self.use_llm:
            context = (f"intent={classification.intent} "
                       f"priority={classification.priority} "
                       f"escalate={escalation.escalate}")
            draft, llm_used, llm_note = llm.polish_reply(draft, context)

        result = TriageResult(
            ticket=ticket, classification=classification, kb_hits=hits,
            checklist=checklist, questions_for_user=questions,
            escalation=escalation, sla=sla_risk, draft_reply=draft,
            llm_used=llm_used, llm_note=llm_note,
        )
        if self.audit_log:
            append_audit(self.audit_log, result)
        return result

    def triage_dict(self, data: dict) -> TriageResult:
        return self.triage(Ticket.from_dict(data))
