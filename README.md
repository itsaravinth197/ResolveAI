# ResolveAI

**Every decision deserves evidence.**

ResolveAI is an explainable multi-agent investigation platform for e-commerce payment, delivery and refund disputes. It does not pick a winner. It checks the records, finds where statements and evidence disagree, requests exactly what is missing, explains each recommendation, and keeps a tamper-evident audit trail. When evidence is insufficient it says so and names the next step.

![Workspace](docs/screenshots/workspace.png)

## What is implemented

| Area | Status |
|---|---|
| Five agents: Payment, Fulfilment, Policy, Evidence Consistency, Investigation Coordinator | Working, rule-based and deterministic |
| Dynamic evidence requests with a stated reason for each item | Working |
| Contradiction detection (claim vs record, claim vs claim, claim vs policy, identifiers, dates, serials, photo timestamps) | Working |
| Explainable recommendation (supporting, contradicting, missing, policy basis, sufficiency, next action) | Working |
| What-if simulator (hypothetical evidence, before/after diff, never mixed with real evidence) | Working |
| Evidence relationship graph (React Flow) | Working |
| Hash-chained audit log with verification, plus stored-result and file integrity checks | Working |
| Case CRUD, document upload (PDF, JPG, PNG, TXT), text/field extraction, optional OCR | Working |
| Dashboard computed from stored cases | Working |
| PDF case report | Working |
| Five synthetic sample disputes | Working |
| LLM narration (Groq) | Implemented, **not exercised in development** (no key available). Falls back to a template. |

## Design decisions you should know about

* **Decisions are rule-based, not LLM-generated.** Agents emit structured findings; the coordinator applies explicit rules. The optional LLM only rewrites the final summary and is labelled as such. This is deliberate: the product's claim is that its conclusions are traceable.
* **LangGraph is not used.** The workflow is a fixed dependency order (payment, fulfilment → policy → consistency → coordinator) with selective re-runs. A hand-written orchestrator is smaller and easier to audit than a graph framework here. The agent interface is simple enough to port to LangGraph if branching workflows are added.
* **Evidence sufficiency is a checklist, not a probability.** `coverage = satisfied requirements / total`, and the level is *Insufficient* if any critical requirement is unmet. The method and limits are shown in the UI and report.
* **Policy citations are verbatim** from the supplied text. With no policy, nothing is cited and the policy is requested.
* **Image content is never interpreted.** Photos are stored, hashed, and (with OCR) text-extracted; "cracked screen" comes from the description/metadata a human supplies, not from computer vision.
* **The audit check proves integrity, not authenticity.** It detects later modification of audit rows, stored investigation results and uploaded files. It cannot show that evidence was genuine when submitted.
* **Every recommendation requires a human decision.** Reviewers approve, modify, reject or request evidence; that action is audited.
* The agent-progress animation in the workspace is a UI replay that runs while the real investigation request executes (the agents finish in milliseconds). Per-agent timings shown in the *Agents* tab are real.

## Quick start

Requirements: Python 3.10+, Node 18+. Optional: Tesseract (OCR).

```bash
./run.sh            # builds the UI and serves everything at http://localhost:8000
```

Or manually, for development with hot reload:

```bash
# terminal 1
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env        # optional
uvicorn app.main:app --reload --port 8000

# terminal 2
cd frontend
npm install
npm run dev                    # http://localhost:5173 (proxies /api to :8000)
```

Open the app, go to **Dashboard**, and load sample **S1**. No API key is required.

OCR (optional): install the Tesseract binary (`apt install tesseract-ocr` / `brew install tesseract`). Without it, scanned PDFs and images are stored and hashed but not read, and the UI says so.

## Tests

```bash
cd backend && python -m pytest -q
```

34 backend tests: all five sample outcomes, claim classification, evidence requests, what-if outcome changes, duplicate vs same-settlement handling, policy conflicts and rulings, no-policy behaviour, verbatim citations, selective re-runs, simulation isolation, document upload (including malformed and unsupported files), audit tamper detection, investigation tamper detection, dashboard, validation and PDF generation.
The frontend is covered by the TypeScript build only; it has no automated UI tests. It was checked manually with browser screenshots of the landing page, workspace, graph, simulator and audit view.

## Sample disputes (all fictional)

| ID | Scenario | Expected outcome |
|---|---|---|
| S1 | ₹45,000 laptop marked delivered, customer denies receipt, no OTP/signature/photo | `INSUFFICIENT_EVIDENCE`: requests OTP, signature, photo, courier report |
| S2 | Customer charged twice for a ₹18,999 phone | `REFUND_EXCESS_RECOMMENDED` (₹18,999) |
| S3 | Paid, seller says dispatched, no manifest or tracking | `SELLER_ACTION_REQUIRED` |
| S4 | Phone "cracked": customer and seller photos conflict, serial numbers differ | `ESCALATE_CONFLICTING_EVIDENCE` |
| S5 | Refund rejected on a 3-day rule; another clause allows 7 days | `ESCALATE_POLICY_CONFLICT` |

Each sample also supports what-if runs that change the outcome (see `docs/DEMO_SCRIPT.md`).

## Architecture

```
React + TypeScript + Tailwind (Vite)
        │  REST /api
FastAPI ── service.py (case lifecycle, runs, simulation, review, dashboard)
   │          │
   │          ├─ coordinator.py  ← Agent 5: orchestration, requests, sufficiency, decision, graph, diff
   │          │     ├─ agents/payment.py       Agent 1
   │          │     ├─ agents/fulfilment.py    Agent 2
   │          │     ├─ agents/policy.py        Agent 3
   │          │     └─ agents/consistency.py   Agent 4
   │          ├─ documents.py (PDF/image/TXT extraction, optional OCR)
   │          ├─ llm.py (optional Groq narration)
   │          └─ report.py (ReportLab PDF)
   └─ db.py  SQLite + hash-chained audit_events
```

### Agent flow

1. **Plan.** Claim types are detected from the complaint and seller response with transparent regex patterns (every match is recorded).
2. **Payment** and **Fulfilment** agents run on structured records. **Policy** parses the supplied policy into clauses and tests explicit conditions (time windows, photographic evidence, proof of delivery, gateway verification, courier investigation) against those facts. **Consistency** builds contradictions and the claim↔evidence map using the other agents' facts.
3. The **Coordinator** derives evidence requests from agent gaps, computes sufficiency, applies per-dispute-type decision rules, records each agent's *stance* and reports disagreements rather than hiding them, and builds the graph.
4. **New evidence** re-runs only the affected agents (e.g. a courier OTP re-runs Fulfilment and Policy; Consistency always re-runs); others are reused and marked as such.

### Database schema (SQLite)

| Table | Columns |
|---|---|
| `cases` | id, created_at, updated_at, title, category, status, review_status, data (JSON case record) |
| `documents` | id, case_id, filename, kind, mime, size, sha256, stored_path, text, extracted (JSON), warnings (JSON), uploaded_at |
| `investigations` | id, case_id, created_at, simulated (0/1), label, trigger, outcome, sufficiency, result (JSON) |
| `audit_events` | id, case_id, seq, ts, actor, event_type, payload (JSON), prev_hash, hash |

Audit hash: `SHA-256(prev_hash ‖ canonical_json({case_id, seq, ts, actor, type, payload}))`, starting from 64 zeros. Investigation events also store the SHA-256 of the stored result; upload events store the file's SHA-256.

## API

Interactive docs at `http://localhost:8000/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Mode flags (LLM, OCR, decision engine) |
| GET | `/api/dashboard` | Aggregates computed from stored cases |
| GET | `/api/samples` · POST `/api/samples/{id}/load?investigate=bool` | Synthetic scenarios |
| GET/POST | `/api/cases` | List / create |
| GET/PUT/DELETE | `/api/cases/{id}` | Read / edit (marks last run stale) / delete |
| POST | `/api/cases/{id}/documents` | Multipart upload (`file`, `kind`); re-runs affected agents if already investigated |
| POST | `/api/cases/{id}/investigate` | Run the full investigation |
| GET | `/api/cases/{id}/investigations` | Run history including simulations |
| POST | `/api/cases/{id}/evidence` | Add real evidence and re-run affected agents |
| GET | `/api/whatif/templates` · POST `/api/cases/{id}/whatif` | Hypothetical evidence and diff (not persisted to the case) |
| POST | `/api/cases/{id}/review` | Human decision: approve / modify / reject / request_evidence |
| GET | `/api/cases/{id}/audit` · `/audit/verify` | Event log and chain verification |
| GET | `/api/cases/{id}/report.pdf` | PDF report |

## Known limitations

* Claim-type detection uses English keyword patterns. Unusual phrasing may be unclassified (the system then reports insufficient evidence and asks for manual classification, or the reviewer can pick the complaint type).
* The policy parser handles numbered clauses and simple conditions (day windows, photo/video, proof of delivery, duplicate verification, dispatch windows, courier investigation). It does not understand arbitrary legal language; discretionary wording is flagged for a human.
* Five dispute types are supported. Multi-party and partial-refund logic are not modelled.
* No computer vision, no document-forgery detection, no identity verification. EXIF capture time is read when present but can be edited.
* Evidence sufficiency requirements are defined by this project's rules, not by any regulator.
* Single-user, no authentication or roles. The reviewer name is self-declared and the audit log is local; it is tamper-*evident*, not tamper-proof (someone with database access could rewrite the whole chain consistently).
* SQLite only. No live payment-gateway or courier integrations; all records are entered or uploaded.
* PDF rupee glyphs need a system TrueType font (DejaVu, Arial); otherwise "Rs." is used.
* No performance, accuracy or scale measurements were taken, and none are claimed.

## Future work

Gateway and courier API connectors; role-based review queues and approvals; multilingual complaint handling; LangGraph for branching workflows; image-forensics and metadata checks as additional (clearly labelled) evidence agents; policy-clause learning from labelled examples; PostgreSQL deployment; external anchoring of the audit-chain head.

## Documentation

* [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md) (also as `.docx`): submission report
* [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md): 4-minute live demonstration
* [`docs/PITCH.md`](docs/PITCH.md): hackathon pitch
