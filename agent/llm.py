"""Optional OpenAI-compatible LLM polish for the draft reply.

OFF by default. The agent is fully functional offline; this module only
runs when the operator passes --use-llm AND sets OPENAI_API_KEY.
The LLM may only rephrase the draft reply -- it never changes the
classification, priority, SLA, or escalation decision, which stay
deterministic and auditable. Any failure falls back to the template draft.

Environment variables:
  OPENAI_API_KEY   required to enable (never hard-code or commit this)
  OPENAI_BASE_URL  default https://api.openai.com/v1 (any compatible API)
  OPENAI_MODEL     default gpt-4o-mini
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


def polish_reply(draft: str, context: str, timeout: float = 20.0) -> tuple[str, bool, str]:
    """Return (reply, llm_used, note). Falls back to the draft on any error."""
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return draft, False, "OPENAI_API_KEY not set; used offline template draft"
    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": (
                "You polish IT service-desk replies. Keep every fact, ticket "
                "number, priority and question. Never promise a fix time. "
                "Never ask for a password. Keep it short and friendly.")},
            {"role": "user", "content": f"Context: {context}\n\nDraft:\n{draft}"},
        ],
        "temperature": 0.3,
    }
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"].strip()
        if not text:
            raise ValueError("empty LLM response")
        return text, True, f"draft polished via {model} (human review still required)"
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError) as exc:
        return draft, False, f"LLM polish failed ({type(exc).__name__}); used offline template draft"
