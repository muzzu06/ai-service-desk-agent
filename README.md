# AI Service Desk Agent — L1 Triage Copilot

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-green)
![Tests](https://img.shields.io/badge/tests-33%20passing-brightgreen)
![Mode](https://img.shields.io/badge/default-offline%20rule--based-orange)

An **offline-first L1 service-desk copilot** that triages a support ticket end to end: it classifies intent/category/priority, retrieves the most relevant knowledge-base articles, builds a diagnostic checklist, recommends escalation (with reasons), estimates SLA risk, drafts a reply for the end user, and writes an audit record — all in **pure Python standard library**, with no packages to install and no API key required.

An optional OpenAI-compatible LLM can *polish the draft reply's wording* if the operator explicitly enables it. The LLM never changes the classification, priority, SLA, or escalation decision: those stay deterministic, explainable, and auditable.

> **Honesty note:** This is a portfolio/learning project I built to combine my L1 support experience with Python. It is not a production system from my employer, and every ticket in `examples/` is fictional sample data written for this repo — no employer, customer, or user data is included. The troubleshooting content reflects the kinds of Windows, Microsoft 365, network, VPN, and printer issues I handle as an IT Support Specialist.

## Demo

Real output from running the agent on the fictional sample tickets in `examples/` (regenerate with `python3 docs/generate_demo_assets.py`):

![Animated demo: the agent triaging a phishing ticket, an office-wide outage, and a VPN ticket](docs/demo.gif)

*Animated demo — the same agent, three very different tickets: phishing escalates to Security, an office outage escalates to Network L2 as P1, and a single-user VPN issue stays at L1.*

| Phishing click → P2, escalate to Security | Office outage → P1, escalate to Network L2 | VPN disconnects → P3, handle at L1 |
| --- | --- | --- |
| ![Phishing ticket triage: security_incident, P2, escalation to Security Team with preservation checklist](docs/demo-phishing.png) | ![Office outage triage: network_connectivity, P1, escalation to Network L2](docs/demo-outage.png) | ![VPN ticket triage: vpn_connectivity, P3, no escalation, KB-ranked checklist](docs/demo-vpn.png) |

Each run shows the full L1 workflow: intent/category/priority classification, SLA risk, escalation decision with reasons, TF-IDF knowledge-base matches, a diagnostic checklist, intake questions, and a draft user reply that a human reviews before sending.

## Why I built this

On a busy service desk, the first five minutes of a ticket are repetitive: work out what the issue actually is, set impact/urgency/priority, find the right KB article, ask the standard intake questions, and decide whether it stays at L1 or escalates. Doing that consistently — especially on night shifts and high-volume days — is exactly where a copilot helps, as long as a human stays in control of anything sent to the user or changed on a system.

This project encodes that first-five-minutes workflow as transparent rules plus local KB retrieval, so it can be inspected, tested, and improved like any other piece of support tooling.

## Features

| Capability | How it works |
| --- | --- |
| Ticket intake | JSON file, stdin, or CLI flags (`--subject`, `--description`, `--impact`, `--urgency`, `--affected-users`, `--created-at`, …) |
| Intent & category classification | Weighted phrase rules for 10 intents (password reset, VPN, Outlook/M365, printer, slow PC, network, software install, hardware, security incident, access request) + `other`; subject terms weigh double |
| Priority | ITIL-style impact × urgency matrix (P1–P4); impact/urgency inferred from affected-user count and wording, or supplied explicitly; security incidents are never left at P3/P4 |
| Knowledge-base retrieval | TF-IDF cosine similarity over local Markdown articles in `kb/`, implemented from scratch with the stdlib; article titles are weighted higher |
| Diagnostic checklist | Merges the top KB article's checklist with the per-intent L1 checklist, de-duplicated by token overlap |
| Intake questions | Intent-specific questions plus standard scope/change/error questions |
| Escalation decision | Rule-based recommendation with human-readable reasons and a target team (Network L2, Security, M365 Admin, …) |
| SLA risk | Response/resolution targets per priority; age vs. resolution target → `low` / `medium` / `high` / `breached` / `unknown` |
| Draft user reply | Template-based, asks the intake questions, never promises a fix time, never asks for a password |
| Audit log | Append-only JSONL recording the *decision* (intent, priority, escalation, SLA risk, KB articles) without storing the ticket description or requester details |
| Optional LLM polish | OpenAI-compatible API via environment variables; off by default; any failure falls back to the offline draft |

## Architecture

```mermaid
flowchart TD
    A[Ticket intake<br/>JSON / stdin / CLI flags] --> B[Classifier<br/>intent · category · impact × urgency → priority]
    B --> C[KB retrieval<br/>TF-IDF over kb/*.md]
    C --> D[Checklist builder<br/>KB steps + intent steps, de-duplicated]
    B --> E[Escalation rules<br/>decision + reasons + target team]
    B --> F[SLA risk<br/>age vs. resolution target]
    D --> G[Draft reply<br/>template, human-reviewed]
    E --> G
    G -. optional, off by default .-> H[LLM polish<br/>OpenAI-compatible API<br/>wording only]
    B --> I[Audit log<br/>JSONL, decisions only]
    E --> I
    F --> I
    G --> J[Triage result<br/>text or JSON]
    H --> J
```

### Repository layout

```
ai-service-desk-agent/
├── agent/
│   ├── __main__.py      # python3 -m agent
│   ├── cli.py           # triage / batch / search-kb subcommands
│   ├── engine.py        # pipeline: classify → retrieve → checklist → escalate → reply
│   ├── classifier.py    # intent/category/priority rules
│   ├── kb.py            # Markdown KB loading + TF-IDF retrieval
│   ├── checklists.py    # per-intent checklists and intake questions
│   ├── escalation.py    # escalation rules and target teams
│   ├── sla.py           # SLA targets and risk estimation
│   ├── reply.py         # draft end-user reply templates
│   ├── llm.py           # optional OpenAI-compatible reply polish
│   ├── audit.py         # JSONL audit log
│   └── models.py        # Ticket / Classification / TriageResult dataclasses
├── kb/                  # 6 Markdown articles (password, VPN, Outlook/M365,
│                        #  printer, slow PC, network)
├── examples/
│   └── sample_tickets.json   # 8 fictional sample tickets
├── tests/               # 33 unit tests (unittest, stdlib)
├── requirements.txt     # intentionally empty: stdlib only
└── README.md
```

## Quick start

Requires Python 3.10+. Nothing to install.

```bash
git clone https://github.com/muzzu06/ai-service-desk-agent.git
cd ai-service-desk-agent

# Run the test suite
python3 -m unittest

# Triage one ticket from the command line
python3 -m agent triage \
  --subject "VPN keeps disconnecting while working from home" \
  --description "The VPN connects for a few minutes then drops with an error. Normal internet works fine without VPN. I cannot access shared drives and I am blocked." \
  --ticket-id INC-1001 \
  --created-at "2026-12-28T09:00:00+05:30" \
  --now "2026-12-28T11:30:00+05:30"

# Triage all sample tickets (add --audit-log audit.jsonl to record decisions)
python3 -m agent batch --input examples/sample_tickets.json --now "2026-12-28T11:30:00+05:30"

# Search the knowledge base directly
python3 -m agent search-kb "outlook not receiving email"

# Machine-readable output for piping into other tools
python3 -m agent triage --subject "Outlook not receiving email" --format json
```

### Sample output

Real output from the VPN command above (the `--now` flag pins the clock so the SLA age is reproducible):

```text
Ticket INC-1001: VPN keeps disconnecting while working from home
  Intent: vpn_connectivity  Category: Network  Priority: P3 (impact=low, urgency=high, confidence=0.83)
  Matched signals: vpn
  SLA risk: low — 2.5h of 24h resolution target used
  Escalation: no (handle at L1)
  Knowledge base:
    - [0.39] VPN Connectivity Troubleshooting
    - [0.09] Network Connectivity Troubleshooting
    - [0.07] Password Reset and Account Lockout
  Diagnostic checklist:
    [ ] Confirm normal internet browsing works with the VPN disconnected
    [ ] Note the exact VPN error code and client name/version
    [ ] Confirm password and MFA work on another service such as webmail
    [ ] Restart the VPN client and retry once
    [ ] Test on a mobile hotspot to isolate home ISP or router issues
    [ ] Check whether other remote users are affected (possible gateway issue)
  Questions for the user:
    - What error does the VPN client show, and does normal internet work without VPN?
    - When did the issue start, and did anything change just before it (update, new device, password change)?
    - Is it only you affected, or are colleagues seeing the same thing?
    - What is the exact error message, if any? A screenshot helps.

  Draft reply (human review required):

    Hi,

    Sorry the VPN is giving you trouble while working remotely.
    Your ticket INC-1001 is logged as P3 (Network).

    To help us fix this faster, could you confirm:
      1. What error does the VPN client show, and does normal internet work without VPN?
      2. When did the issue start, and did anything change just before it (update, new device, password change)?
      3. Is it only you affected, or are colleagues seeing the same thing?

    Please reply on this ticket thread rather than opening a new one, and never share your password with anyone, including IT.

    Thanks,
    IT Service Desk

  Mode: offline rule-based mode
```

Running the batch over the 8 fictional sample tickets classifies them as: VPN (P3, L1), password lockout (P3, L1), Outlook (P3, L1), printer (P3, L1), slow PC (P3, L1), whole-office network outage (**P1, escalate → Network L2**), phishing click (**P2, escalate → Security Team**), and a no-rush software install (P4, L1) — `8 tickets triaged, 2 recommended for escalation.`

### Ticket JSON format

```json
{
  "ticket_id": "INC-1001",
  "subject": "VPN keeps disconnecting while working from home",
  "description": "Normal internet works fine without VPN. I am blocked.",
  "requester": "sample-user-1",
  "channel": "email",
  "affected_users": 1,
  "created_at": "2026-12-28T09:00:00+05:30"
}
```

`impact` and `urgency` (`low` / `medium` / `high`) are optional — when omitted they are inferred from `affected_users` and the ticket wording. A file may contain one ticket object, a list, or `{"tickets": [...]}`.

### Optional LLM reply polish

Off by default. To enable, set environment variables and pass `--use-llm`:

```bash
export OPENAI_API_KEY="..."                       # never commit this
export OPENAI_BASE_URL="https://api.openai.com/v1"  # any OpenAI-compatible API
export OPENAI_MODEL="gpt-4o-mini"
python3 -m agent triage --subject "Printer offline" --use-llm
```

If the key is missing or the request fails, the agent silently falls back to the offline template draft and says so in the output (`llm_note`). Only the draft reply text and a small context string (intent/priority/escalation flag) are sent — and only when the operator opts in.

## How the decisions work

- **Classification** scores weighted phrases per intent (subject matches count double) and reports the matched signals plus a confidence score. Confidence is a normalised rule score, **not** a calibrated probability — it is useful for spotting weak matches (which trigger a "needs human triage" escalation), nothing more.
- **Priority** comes from an impact × urgency matrix, the same approach used in ITIL-aligned triage. A single blocked user is typically P3; a whole office down with high urgency is P1.
- **KB retrieval** tokenises each Markdown article, computes inverse document frequencies across the KB, and ranks by TF-IDF cosine similarity. Adding an article is just dropping a new `.md` file into `kb/` with a `# Title` and a `## Diagnostic checklist` section.
- **Escalation** fires for security incidents, P1s, large affected-user counts, possible server/data-loss impact, repeat unresolved issues, and low-confidence classifications — always with the reasons listed.
- **SLA risk** compares ticket age with illustrative resolution targets (P1: 4h, P2: 8h, P3: 24h, P4: 72h).

## Safety and human-in-the-loop design

- **Nothing is sent or changed automatically.** The agent produces a checklist, a recommendation, and a *draft* reply. A human analyst reviews, edits, and sends; a human makes the final escalation call.
- **The LLM cannot change decisions.** It may only rephrase the draft, under instructions to keep every fact and question, never promise a fix time, and never ask for a password. Classification, priority, SLA, and escalation are deterministic rules.
- **No secrets in the repo.** The API key comes only from the environment; `.env` and audit logs are git-ignored.
- **Audit log minimises data.** It records decisions (ticket ID, intent, priority, escalation, SLA risk, KB articles used), not ticket descriptions or requester details.
- **Security tickets are handled conservatively.** A possible phishing/compromise ticket escalates to Security and the draft tells the user not to click anything else; the checklist says to preserve evidence and only reset credentials as Security directs.
- **Identity before password resets** is baked into the password checklist and KB article, and every draft reply reminds users never to share their password, including with IT.

## Design decisions

1. **Stdlib only.** No `pip install`, no version conflicts, runs anywhere Python does — including locked-down support workstations. TF-IDF and the LLM client are small enough to implement directly (`urllib`).
2. **Rules before ML for decisions.** An L1 analyst must be able to explain *why* a ticket is P1 or escalated. Weighted phrases + a priority matrix are auditable in a way a black-box classifier is not, and they work offline with zero training data.
3. **Markdown KB.** Articles are readable and editable by support staff without touching code, and the same files double as documentation.
4. **Injectable clock (`--now`).** SLA behaviour is testable and demo output is reproducible.
5. **Graceful degradation.** Missing KB folder, missing `created_at`, missing API key, or a failed LLM call all produce a useful result with an explicit note instead of a crash.

## Limitations

- Keyword rules miss paraphrases, typos, and non-English tickets; a real deployment would add a trained classifier or embeddings retrieval and measure accuracy on labelled tickets.
- Confidence is an uncalibrated rule score, not a probability.
- SLA targets are illustrative wall-clock hours — real desks measure business hours and pause the clock while waiting on the user.
- TF-IDF retrieval is lexical: it will not match synonyms the way embedding search would, and it depends on KB articles being well written.
- No integration with a real ITSM tool (ServiceNow, Jira Service Management, Freshservice, …) yet; input/output is JSON and CLI text.
- The draft reply is a starting point, not a send-ready message for every situation — hence mandatory human review.

## Testing

```bash
python3 -m unittest
# Ran 33 tests in ~0.05s — OK
```

Tests cover classification (including P1 outage and security-incident handling), KB ranking and checklist extraction, the full triage pipeline, escalation paths, SLA risk bands, audit-log contents, LLM fallback without an API key, and the CLI (text, JSON, batch, KB search).

## Lessons learned

- Encoding triage as rules forced me to make my own L1 judgement explicit — especially the impact/urgency line between "one blocked user" and "escalate now".
- Scope questions ("only you, or everyone?") do more work than any single diagnostic step; the checklist order reflects that.
- De-duplicating merged checklists needed token-overlap matching, not string equality — KB wording and analyst wording rarely match exactly.
- Keeping the LLM on a short leash (wording only) made the system *more* trustworthy, not less capable.

## Roadmap

- [ ] ITSM webhook/API adapters (e.g. Jira Service Management, Freshservice) behind the same engine
- [ ] Labelled-ticket evaluation set and accuracy reporting for the classifier
- [ ] Embedding-based KB retrieval as an optional mode, compared against TF-IDF
- [ ] Business-hours SLA calendars with pause-on-user-waiting
- [ ] Duplicate/similar-ticket detection across a queue
- [ ] Simple web UI for analysts who prefer a form over a CLI

## Author

**Mohammed Muzammil Shariff** — IT Support Specialist at KUN Innovations, Mysuru (since April 2023). Targeting Service Desk / L1 Support roles, remote or Bengaluru-based.

- GitHub: https://github.com/muzzu06
- LinkedIn: https://www.linkedin.com/in/muzammil-shariff-0b463a26a/

## Licence

MIT — see [LICENSE](LICENSE).
