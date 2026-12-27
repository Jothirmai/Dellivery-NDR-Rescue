# Dellivery NDR Rescue

A single-process Python pilot with a multilingual conversation engine, web chat, SQLite action journal and live operations desk. [Architecture](ARCHITECTURE.md) · [Discovery and success measures](docs/discovery.md).

## Review the pilot

[Open the live desk](https://dellivery-ndr-rescue-ik9u.onrender.com/) · [Health](https://dellivery-ndr-rescue-ik9u.onrender.com/healthz) · [Walkthrough](docs/walkthrough.md)

Render Free may take a minute to wake. Use synthetic data. The desk isolates each visitor. Dashboard actions are simulated, and the public address flow checks six-digit pincodes against the sandbox using a separate lookup tenant. Both evaluation endpoints perform actual sandbox writes using the supplied key. They are isolated from public visitors. To view real polling and writes in a private desk, run with TMS_KEY and OPS_PASSWORD.

| Try | What to check |
|---|---|
| [Unreachable](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=late) | Send an eligible day, then the slot separately. Change it before confirming. |
| [Address](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=addr) | Try 123456, then 560038. Check the revised address before approving. |
| [COD](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=cod) | Ask about UPI, then choose prepaid or keep COD. Payment is unverified. |
| [Refusal](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=want) | Dispute the order and review the return before confirming. |
| [Future delivery](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=future) | Check Sunday exclusion and the three-day limit. |
| [Browser call](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=voice) | Opt in, stay silent, then answer and choose a time in chat. |

The public endpoints are for sandbox keys only. Render Free restarts can interrupt conversations and reminders. Reopen the demo from the links above if the session expires.

## Mixed-language chat

Open [a new conversation](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=late). The support menu includes Telugu script and Telugu-English in addition to English, Hindi, Hinglish and Tamil. Common Tanglish spellings use Tamil replies. Intent matching works on a normalized copy. The timeline keeps the original wording subject to sensitive-data redaction.

| Message | Expected behavior |
|---|---|
| Repu evening delivery cheyandi | Review tomorrow evening in Telugu-English |
| రేపు కాదు, ఎల్లుండి సాయంత్రం | Review the day after tomorrow in Telugu |
| kl nhi parso shaam | Discard tomorrow and review the later evening in Hinglish |
| naalaikku kaalai | Review tomorrow morning in Tamil |
| online vaddu | Remove a pending prepaid switch |
| messages pampakandi | Opt out and suppress future messages |

Sunday and booking-window restrictions still apply. Approve only after reading the summary. These are supported phrases, not universal translation. Browser voice audio remains English. Use synthetic data.

## Run locally

Use Python 3.12 with time zone data. No credentials needed for the 12 synthetic demo cases.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:8000. Search for **8135**, open **Customer chat**, choose a slot, then confirm. Open **Timeline** to see the result. For takeover, claim the Wakefit dispute and send a customer message. The agent stays silent. Add a private note, insert a translated reply or resume automation. Switch to **Team lead** for workload and outcomes. The operator selector demonstrates ownership. It is not authentication.

## Sandbox and test hooks

The hosted [TMS](https://d2fx6o52qv8n2b.cloudfront.net/) issues separate sandbox keys via POST /v1/sandbox/tenants. Inject secrets with your host's secret store. Never commit the dataset or local database.

| Variable | Behavior |
|---|---|
| TMS_KEY | Optional. Poll all open NDR pages for this tenant instead of seeding the simulation. Customer actions modify that sandbox. |
| OPS_PASSWORD | HTTP Basic password for the desk, required with TMS_KEY. Use a TLS proxy and restrict access. |
| ENABLE_EVAL | Set to 1 to enable both exact evaluation endpoints. Off by default. |
| HOST, PORT | Defaults 127.0.0.1 and 8000 |
| DB | SQLite path, defaults to rescue.db. Use a writable persistent volume. |

POST /api/eval/conversations accepts a JSON object containing awb and tms_api_key. POST /api/eval/conversations/{id}/messages accepts text. Responses include conversation_id and messages with text. Each evaluator key gets a separate namespace from the desk, even when the same AWB exists. Repeating the start call reattaches to the persisted case. Keys remain in process memory, so repeat start after restart. Use a fresh tenant for a fresh assessment. Gate network access to the test hooks to trusted evaluators.

The client shares a rolling 30 requests/minute limit by key, follows next_page, backs off on 5xx and observes Retry-After. The server serializes case modifications, saves each job and idempotency token before submission, reuses the token on retry and checks shipment state after exhausted retries. Interrupted submissions go to review. Multi-action changes run address, payment mode and re-attempt in sequence. Partial results remain in the timeline. No automatic rollback.

## Evaluation

```sh
pip install pytest
python -m pytest -q
python evaluate.py /path/to/dellivery_pack_v1.1.zip
```

The labeled replay uses Wednesday 14 October 2026 IST to avoid Sunday conflicts, a simplified local pincode check, simulated writes and an accelerated clock. It compares action labels, requested day and slot, address fields and rejection of malformed pins. This is a development set, not a held-out benchmark or a measure of conversational quality. The tests also inject lost acknowledgements and verify one logical effect.

## Pilot boundaries

- Local multilingual character-trigram similarity suggests phrases and fallback intents. Rules handle extraction, safety, dates, consent and actions. Optional Gemini receives only predefined intent tags. This first pass can miss paraphrases and complex mixed intents. Exact times, arbitrary new destinations and uncommon address formats require operator verification.
- Pretranslated reply templates work offline. Optional free-form translation uses locally installed Argos Translate and matching language packs. Unsupported pairs show a fallback. Free-form Hinglish has no pack integration.
- No production WhatsApp gateway. Customer chat is a simulation inside the operator desk. The customer preview hides internal notes visually and shares the operator session. Never expose it as a standalone customer portal. The web console polls every four seconds. The no-response worker reminds after one hour and queues after two hours.
- Local DB contains customer content. Use sandbox data only. The demo lacks production identity, per-user authorization, encryption at rest, retention cleanup, durable secret management and a distributed queue. Use one process. Waitress serves the pilot in one process.
- The lead view counts completed non-return actions per opened chat as a recovery proxy. Prepaid means payment mode requested, not paid. The cost calculator requires spend and incremental deliveries. No measured delivery lift or real payment collection.

### Customer chat playground

In simulation mode click **New demo chat**, or append `?try=late`, `?try=addr`, `?try=cod`, `?try=want` or `?try=future` to the root URL. Each opens a fresh synthetic shipment. Reloading the resulting case URL resumes that conversation. The header menu lets you switch language, request human assistance, stop messages or try another demo. The address form keeps the original city. Use fictional data only.

For the browser suite, install Playwright in your test environment and run a separate local simulation with `DB=browser.db PORT=3100 python app.py`. In another terminal run `python tests/browser.py`. Set CHROME to your Chromium executable if it isn't /usr/bin/chromium. The suite creates demo cases and checks all five outcomes, invalid pin correction, language switching, STOP and operator takeover.

### Operations walkthrough

Open the root URL for an operator queue or append `#lead` to start as Fatima. In the simulation the team lead tab switches to Fatima. The team recommends a recipient based on the fewest active cases across three demo operators. Assigning or transferring support work updates the timeline and pauses automation. Select the assignee in the header to work that case. Assignments are guarded against stale revisions. The profile switcher illustrates workflow only and cannot enforce real identities.

Queue cards filter the list. Claim a case to insert a private copilot suggestion, edit a reply, or save an internal note to Timeline. A highlighted customer quote links to its message. Guidance combines case state, the latest message and local phrase matching. The dashboard measures resolution from chat opening to confirmed action. Last activity uses customer activity or chat creation, not an RTO cutoff.

Run `BASE=http://localhost:3200 python tests/desk.py` against a fresh separate demo server on that port with the Playwright prerequisites above. This test claims and transfers an example dispute, checks internal note visibility and verifies mobile navigation. Use a fresh test DB for each run.

## Deploy a sandbox

[Create a Render blueprint](https://render.com/deploy?repo=https://github.com/Jothirmai/Dellivery-NDR-Rescue) using render.yaml. PUBLIC_DEMO isolates synthetic queues by signed browser session over HTTPS. For polling, set OPS_PASSWORD and TMS_KEY and disable PUBLIC_DEMO. Free instances sleep and lose SQLite state on redeploy or restart. Use synthetic data only, warm up /healthz before judging and disable ENABLE_EVAL after testing. Use a persistent disk for longer trials.

Optional Gemini support reads GEMINI_API_KEY or a private file specified by GEMINI_KEY_FILE. Set GEMINI_MODEL to an available free-tier Flash Lite model in your project. Leave billing disabled. The router sends ordered intent tags for ambiguous messages, caps requests at four per minute and accepts only approved clarification categories. A missing key, quota error or timeout leaves local handling active. Health reports configuration only. Never put credentials in static files or Git.

Edit brands.json to override tone, action paths and languages by exact brand name. Restart after changes. See [walkthrough](docs/walkthrough.md).

### Verify a deployment

Run `BASE=https://your-service.onrender.com PYTHONPATH=. python tests/submission.py` against your own trusted host. It creates a disposable sandbox tenant, sends messages through both evaluation endpoints for all five reason codes and checks the TMS after each confirmation and replay. Allow for cold starts and the sandbox's rolling request quota. Run the browser suites with the same BASE after the health check.

## [Try a browser voice call](https://dellivery-ndr-rescue-ik9u.onrender.com/?try=voice)

Select **Enable demo call** and keep the customer chat open without replying. The server schedules one reminder at 5 seconds and one call at 12 seconds. Allow a few seconds for polling. Answer to hear the English automated menu (synthesized locally with Flite SLT). Choose 1 to pick a slot and confirm in chat, 2 for support or 9 to opt out. Declining or missing the call leaves the order unchanged. Check Timeline in the desk.

In a regular fresh chat, explicit opt-in enables one in-app call after 90 minutes and a reminder at one hour. Customer replies and takeover cancel pending calls. The browser needs an active tab and audio enabled. No PSTN, microphone, recording, background push or telephone provider. Render Free sleep or restart can interrupt timers. The evaluator API does not assume voice consent. Run tests/voice.py with BASE set to the service URL for the browser test.
