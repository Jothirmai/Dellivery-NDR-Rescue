# Dellivery NDR Rescue architecture

A non-delivery report (NDR) starts a conversation. The customer reviews a proposed change. The transport management system (TMS) determines whether the change succeeded.

```mermaid
flowchart LR
  T[TMS sandbox] -->|Open NDR pages| P[Private poller]
  P --> A[Flask case API]
  E[Evaluator] -->|AWB and tenant key| A
  A <-->|Messages and revisions| C[Customer web chat]
  A <-->|Queue and takeover| O[Ops console]
  A --> R[Conversation rules]
  R -->|Intent tags only| G[Optional Gemini classifier]
  G -->|Clarification category| R
  R -->|Validated and confirmed jobs| W[TMS client]
  W -->|Idempotent writes and readback| T
  A <--> D[(SQLite cases and events)]
  W -->|Progress via case callback| D
  B[Reminder and review worker] <--> D
```

## Entry points and isolation

| Mode | What happens |
| --- | --- |
| [Public demo](https://dellivery-ndr-rescue-ik9u.onrender.com/) | Each signed browser session gets a synthetic desk. Address serviceability uses a separate sandbox lookup tenant. Shipment changes are simulated. |
| Private desk | With TMS_KEY and OPS_PASSWORD, the worker polls open NDRs, follows pagination and writes confirmed changes to that tenant. |
| Evaluation | With ENABLE_EVAL=1, the two routes below use the evaluator's sandbox key. Their cases are separate from public demo cases. |

1. POST `/api/eval/conversations` with `{"awb":"…","tms_api_key":"…"}`. The server reads the NDR and shipment, checks opt-out state and returns a conversation ID and messages.
2. POST `/api/eval/conversations/{id}/messages` with `{"text":"…"}`. The handler processes the turn synchronously and returns messages after any attempted writes. The evaluator can inspect the sandbox independently.

The key stays in process memory. A restart requires another start request. Case IDs scope access to evaluation turns, so treat them as sensitive. Use disposable sandbox credentials only.

## How a delivery decision works

For “repu kaadu ellundi morning”, [mixed.py](mixed.py) normalizes Telugu-English and removes the rejected day. [agent.py](agent.py) checks the requested morning against the current date in India, the three-day horizon and the Sunday exclusion. An unavailable date triggers a new choice. An eligible date produces a summary. The customer can edit it before confirming.

[language.py](language.py) supplies localized replies and [brands.json](brands.json) limits languages and actions. For ambiguous text, [intelligence.py](intelligence.py) sends only predefined intent tags to Gemini. It accepts a small set of clarification categories. Rules retain control of consent, validation and writes. Local classification remains available during quota errors or timeouts.

A dispute can move to review. Human takeover pauses automation. STOP takes priority even during takeover and records opt-out locally before transport synchronization. After silence the worker sends one reminder at one hour and queues review at two hours. An opted-in browser can ring at 90 minutes. The [accelerated demo](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=voice) needs an open tab and plays an English audio menu. It does not dial telephone numbers.

## What if a successful write loses its response?

1. [app.py](app.py) serializes updates per case. The desk rejects stale customer revisions. The journal stores pending jobs and their idempotency keys before transmission.
2. The agent checks current shipment state before a business change. Combined changes run in address, payment and re-attempt order. Each job has its own key.
3. [tms.py](tms.py) shares a rolling 30-request-per-minute budget by tenant, honors Retry-After and uses bounded retries with backoff and jitter. Retries reuse the original key.
4. After an uncertain result, the agent compares the shipment with the requested fields. A match can reconcile the job. Otherwise the operator sees an unverified update. Prior acknowledgements stay visible. There is no automatic rollback or blind resubmission after an interrupted process.

## Operations and deployment

Waitress serves Flask and the static web clients from one Docker process. The desk polls every four seconds. SQLite holds case state, event history, muted recipients and rate-limit records. The recovery percentage counts confirmed non-return actions per opened case. Final delivery and incremental RTO reduction require carrier outcomes and a control cohort.

Render Free can sleep between visits, delaying the first response and timers. Local data can disappear on restart or redeploy. The deployment is independent of the developer's workstation. Continuous uptime is not guaranteed. Production needs durable storage, a persistent job queue, authenticated operator roles, tenant access controls, a retention policy and monitoring for stalled writes. The demo role picker is for simulation only.

## Verification

The [pilot workflow](.github/workflows/pilot.yml) runs the supplied 300-case replay separately from unit and browser tests. [Fresh mixed-language cases](test_field_messages.py) include revoked consent, payment corrections and opt-outs. [Submission checks](tests/submission.py) exercise both public routes with a disposable tenant and compare TMS timelines before and after duplicate messages. Lost acknowledgements are injected in [backend tests](test_rescue.py).

See [setup and test commands](README.md), [discovery](docs/discovery.md) and the [incident walkthrough](docs/walkthrough.md).
