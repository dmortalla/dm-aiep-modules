# ADR-009 — Hosted BYOK execution boundary

- Status: implemented candidate for independent review
- Scope: Module 6 hosted BYOK enhancement on the existing B+ architecture
- Evidence: offline adapter and cockpit verification. External inference and
  deployment acceptance are pending.

## Decision

Use the Gemini Developer API and the allowlisted `gemini-3.5-flash-lite` model.
The adapter uses the repository's existing HTTPX dependency to enforce a fixed
TLS destination, one request per call, private header authentication, no
redirects or environment proxies, and a bounded response read. The adapter
implements the same model gateway contract as Ollama. The accepted LangGraph
graph schedules Researcher, Analyst, and Critic in sequence and validates each
handoff. CrewAI and Google ADK retain their accepted roles. The frozen source
requirements do not require hosted execution on each runtime.

The dedicated workstation launcher injects hosted execution capability for a
single-user loopback cockpit. The existing Local Ollama launcher remains the
trusted entry point for its credential-free ADR-008 NORMAL run. The stock entry
point keeps both inference actions unavailable unless the deployment owner
enables authorized sign-in (see Deployed authorized sign-in).

Gemini requests carry the authoritative role schema as `responseJsonSchema`,
matching the schema constraint the local adapter sends. Google documents that
unsupported schema keywords are ignored, so application validation stays the
authority. Google AI Studio now issues authorization keys by default; the
key-shape check accepts the period those keys contain.

## Workstation verification procedure

Complete the zero-charge preflight below first. From the repository root with
the existing environment available, run
`uv run --locked --offline python module-06/run_hosted_byok.py` and visit
`http://127.0.0.1:8502`. Open **Live BYOK**, select **gemini** and
**gemini-3.5-flash-lite**, and review the task and bounds. For a separately
authorized live verification, enter a Gemini API key for your own verified
Google project, confirm the checkbox and select **Authorize and run once**.
Use non-sensitive task text. Google receives the task and the validated
contributions that the graph passes to later roles.

Before a submit, **Clear credential form** discards the draft. Submission
clears the password field. **Cancel hosted run** requests supervised
cancellation. A request already sent may still complete or incur charges
at Google. The result displays current LangGraph transitions, validated
role text, duration, call counts, token counts when known, and local
LangSmith, OpenTelemetry and metrics projection states.

Independent offline verification from the repository root:

```powershell
uv run --locked --offline pytest -p no:cacheprovider module-06/tests/test_hosted_byok.py -q
```

The test-owned mock transport exercises the actual hosted adapter, private
worker protocol, LangGraph run and cockpit. Its canned Gemini responses supply
offline integration evidence. OTel and LangSmith projections are local. A
verified provider run requires the operator's own key, a completed zero-charge
preflight (see below), and a separate run record with no payload or secret.

## Execution limits

| Control | Workstation profile |
| --- | --- |
| Model calls | Three sequential calls, no repair, retry, fallback, tools, or grounding |
| Admission | One active hosted run per process, no waiting queue |
| Deadlines | 20 seconds per call, 75 seconds for the workflow, bounded worker reap |
| Task and role prompt | 1,500 task characters, existing 8,192-character prompt ceiling |
| Output and reply | Request 1,500 tokens per call, reject reported output plus thinking above that limit, 12,000 bytes of role text, 64,000 bytes of HTTP body |
| Billing | Google project attached to the submitted key. Billing tier and currency spend are controlled and verified separately in that project |

The app does not probe credentials, preflight billing, or activate payment.
Provider token reports and abort behavior cannot establish a hard dollar cap.
The provider may return incomplete usage, and cancellation cannot reverse a
request already received. Provider availability, model conformance, actual
billing, and readiness at scale require separate evidence.

## Deployed authorized sign-in

The candidate offers self-service sign-in on a deployed app. The stock
`app.py` offers hosted execution only when all of the
following hold; otherwise it shows no key field.

- Server-side secrets contain a Streamlit `[auth]` OpenID Connect provider and
  `[hosted_byok]` with `enabled = true` and `single_process = true`.
- `st.user` reports a logged-in Google identity with verified email, stable
  `sub` and an unexpired `exp`. No individual email list is used.

Authorization is evaluated on every full page rerun, including the submitting
one, but not on the progress refresh during a run. Losing
it discards the session and cancels that session's active run. Signing in grants
no operator credential and no unlimited resource: the submitted key is the only
provider credential and each run needs its own explicit confirmation.

### Resource controls and their actual scope

Tier 1 admission and hourly quotas are process-local and reset on restart. The
human accepted residual overlap and empirical topology verification; these are
not deployment-wide or durable guarantees. A separately scheduled watchdog
observes the supervisor pipe without reading its contents and terminates the
gateway worker on pipe loss or its elapsed-time deadline. A process-local
80-second admission lease uses ownership tokens so an old completion cannot
release a newer slot. A paused container cannot execute its watchdog until
scheduled again; lease expiry is not independent proof of termination. An
already sent provider request may continue and incur charges. There is no
automatic replay. Deployed security acceptance remains required.

Operational limitations of the Tier 1 fence (Step 10.6):

- The watchdog is a separate interpreter, so it still runs while inference holds
  the worker's GIL. It kills the worker when (a) the supervisor pipe breaks or
  closes, (b) the monotonic deadline passes, or (c) the wall-clock deadline
  passes. Deadline is the run budget plus a 3 s margin. Either clock alone ends
  the worker, so a host suspend (which pauses the Linux monotonic clock) or a
  forward wall-clock step shortens, and never extends, worker life. A backward
  wall-clock step is bounded by the monotonic clock. The slot lease applies the
  same two-clock rule.
- The watchdog exits when its worker has exited; if the watchdog itself dies,
  the worker exits immediately. It never reads protocol or credential bytes.
- Verified offline here: real Windows subprocess termination on either deadline
  clock, supervisor pipe close, blocked offline gateway, and watchdog loss. The
  Linux `pidfd_open`/`poll`/`pidfd_send_signal` branch also passed ten focused
  WSL subprocess checks covering both clocks, pipe loss, invalid deadlines,
  target exit and watchdog loss. The complete blocked-gateway path and worker
  start/reap still need deployed Linux acceptance. Linux kernels older than 5.3
  lack `pidfd_open`; the worker then fails to start and the run fails closed.
- A watchdog cannot act while its container is frozen. After thaw it acts within
  about 0.1 s, so overlap is bounded by the freeze plus thaw time, not proven
  zero. This residual risk is the human-accepted one.
- A lease expiring does not itself terminate anything; it only frees admission.
  An attempt that has already lost ownership is refused, but an attempt admitted
  just before expiry can still run to its own fence. Residual overlap is
  therefore accepted and bounded by the lease/fence controls whenever the host
  is scheduled; it is not zero. Quotas reset on restart.

| Guarantee | Control | Scope |
| --- | --- | --- |
| Per-workflow hard limits | Three calls, 20 s and 75 s, size and token ceilings | Every run, enforced by the app |
| Per-process admission | One active run, no queue | One serving process |
| Per-identity quota | Five admitted starts per rolling hour; up to 10,000 identity records, capacity fails closed | One serving process, in memory |
| Aggregate rate | 60 admitted starts per rolling hour for all identities | One serving process, in memory |
| Persistence across restarts or instances | None | Not provided |

Quotas reset on restart and are not shared across processes. The
single-process setting is an operator assertion, not an enforced platform
guarantee: the reviewed Streamlit Community Cloud pages state per-app resource
ceilings (about 2 CPU cores and 2.7 GB memory, dated February 2024) and sleep
after 12 idle hours, but do not state whether an app is one process or can
scale out. The provider cost of a run falls on the user's own project, so no
shared-persistence guarantee protects operator money; the controls above bound
host work, which the platform's per-app ceiling also bounds. If the app were
ever served by several processes, worst-case host work grows with their count
and per-identity quotas become per-process. A shared coordinator is justified
only if that is observed or the deployment must tolerate it; it is not required
to enable the owner-approved pilot.

Owner configuration (values are placeholders; never commit them):

```toml
[auth]
redirect_uri = "https://<app>.streamlit.app/oauth2callback"
cookie_secret = "<long random value>"
client_id = "<OAuth client id>"
client_secret = "<OAuth client secret>"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"

[hosted_byok]
enabled = true
single_process = true
```

`st.login` needs `Authlib>=1.3.2`, which the locked environment already
contains. Streamlit keeps its identity cookie for 30 days; this gate also
requires an unexpired ID token, so users sign in again when it expires.

### Acceptance still required before enabling

Independent review of this candidate, then owner approval to create the OAuth
client, set secrets and deploy. On the deployed app verify: sign-in, refusal of
anonymous access to live execution, sign-out cancellation, WebSocket origin behaviour
(Community Cloud documents that it forces XSRF protection off, while Streamlit
documents that `[auth]` turns it on), absence of secrets in platform logs, the
Linux worker start and reap, memory headroom, and one separately authorized
real-provider run. Offline tests do not establish any of these.

## Zero-charge verification preflight

Maximum authorized provider charge for the first real run is USD 0.00. The app
cannot check billing, so the human operator establishes every condition below
in Google AI Studio and the Google Cloud console before starting the
workstation launcher. If any condition cannot be established, do not run.

1. **Project and key.** Use a dedicated Google project whose Gemini API key you
   created yourself. Record only the project name, never the key.
2. **Free tier, no billing path.** The project must show the free tier in AI
   Studio, and no Cloud Billing account may be linked to it in the Google Cloud
   console (Billing for that project). Google bills Gemini API usage per project
   and applies paid-tier rates once billing is enabled, so a linked billing
   account means do not run. Project tier and quota screens change; trust what
   the console shows today, not this text.
3. **Model and quota.** The AI Studio rate-limit view for the project lists
   `gemini-3.5-flash-lite` with a free limit that admits at least three
   requests, and its token allowance covers three calls of about
   8,000 input and 1,500 output tokens (thinking counts as output). On the
   free tier an exhausted quota should be refused rather than billed; the app
   never retries, so a refusal ends the attempt.
4. **No optional services.** The request uses no grounding, tools, code
   execution, explicit caching or other priced feature, and the code sends none.
5. **Data use.** Free-tier content may be used to improve Google products. Use
   synthetic, non-sensitive task text only.
6. **Execution.** Start the loopback launcher, enter the key only in the masked
   form, choose the allowlisted model, and authorize exactly one run (three
   calls maximum, no repair, retry or fallback, 20 seconds per call, 75 seconds
   overall). Do not rerun on failure and do not switch to a paid project.
7. **Record.** Outcome, roles, transitions, call and token counts, duration and
   worker cleanup only. Never record the key, task text or model output.

Passing this checklist is the operator's attestation. The app and offline tests
cannot establish eligibility or zero charge; real-provider inference is not
verified until that run has completed successfully.

Provider references: [model](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite),
[GenerateContent](https://aistudio.google.com/api-reference/generate-content),
[API keys](https://aistudio.google.com/docs/api-key),
[billing](https://ai.google.dev/gemini-api/docs/billing).
