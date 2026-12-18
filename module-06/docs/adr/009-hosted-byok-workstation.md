# ADR-009 — Hosted BYOK execution boundary

## Current hosted Live BYOK posture — Step 14

The owner confirms ongoing activation at [the existing Module 6 app](https://dm-aiep-modules-module-06.streamlit.app/) after approving Step 13.1 on 2026-12-18. Activation was not independently re-observed in this documentation assignment. Anonymous visitors retain deterministic, keyless access. Hosted **Live BYOK** requires Google sign-in with verified email, a user-entered Gemini key from that user's own project, and **Authorize and run once** for each run. Google Audience Testing is not a basic-sign-in user allowlist: any qualifying verified Google account can sign in. There is a model allowlist, not a user allowlist.

The allowlisted model is `gemini-3.5-flash-lite` only. Current code limits each workflow to three sequential calls, zero repairs, retries or fallback, concurrency one, 20 seconds per call and 75 seconds overall. Task input is limited to 1,500 characters; output is requested at 1,500 tokens per call (reported output plus thinking is checked), role text to 12,000 bytes and HTTP replies to 64,000 bytes. These are execution bounds, not a guaranteed currency cap. Each user is responsible for their Google project billing and quota; free billing is not guaranteed. Use synthetic, non-sensitive tasks.

Admission allows one active hosted run per process, with no queue, five admitted starts per identity and sixty total starts per rolling hour. These in-memory quotas reset on restart and are not shared between serving processes. The single-process setting is an owner assertion; topology and resource evidence is limited, and other signed-in users can occupy shared capacity. A lease expiring is not proof that a worker terminated; a paused container cannot execute its watchdog until scheduled again. Already dispatched provider requests can continue and be billed.

**Local Ollama** remains a separate trusted-local option through `run_local_live.py`, requiring its own explicit authorization and no hosted provider key. It is not enabled for remote visitors by hosted Google sign-in. The Ollama NORMAL profile is separate from the hosted limits above.

### Evidence and accepted residual risks

Step 12.8 independently accepted one bounded deployed workflow and subsequent disablement: three calls, 961 input / 138 output tokens and 4.68 seconds. Completion, counters and worker reaping were application-reported; Free Tier and the provider's daily three-request aggregate were human-confirmed. Exact USD billing was not measured. That single-run approval did not authorize ongoing activation.

Step 13.1 and its human activation decision addendum record the later approval for ongoing access. The owner accepted cookies without Secure (extending earlier acceptance to this wider audience; deployed HSTS unverified), untested hostile WebSocket Origin refusal, and user isolation supported by design/offline tests rather than a live two-user demonstration. Log screening had retention, completeness, correlation and key-pattern limits; recurring file-watch warnings were assessed nonfatal, with secrets polling retained. Resource headroom was not measured. Legitimate WebSocket HTTP 101 does not establish hostile-Origin refusal. These facts do not establish general production readiness, universal security or guaranteed free usage.

Evidence provenance: `module-06-live-byok-step12.8-claude-reviewer-report.txt`, `module-06-live-byok-step13.1-claude-reviewer-report.txt` and `module-06-live-byok-step13.1-human-activation-decision-addendum.txt` in the owner's external TECHADEMY evidence directory. This assignment reused those records; it performed no inference, deployment or fresh hosted checks.

### Owner disable procedure

In the existing hosting console, set `[hosted_byok] enabled=false`, then reload the app and confirm **Hosted execution is disabled in this cockpit** with no key form. Disable on suspected key/data exposure, a key form visible without sign-in, a broken run limit, unexpected cost, serious resource failure or withdrawal of approval. Disabling admission does not cancel an already admitted run or reverse an already dispatched provider charge. Reassess before changing capability, host, hosting, sign-in or Streamlit version. This is an operating procedure, not a configuration change performed by this assignment.


- Status: implemented; ongoing activation authorized by the owner (Step 13.1), activation owner-confirmed at Step 14
- Scope: Module 6 hosted BYOK enhancement on the existing B+ architecture
- Evidence: offline verification plus the scoped deployed live acceptance in Step 12.8; current residual risks accepted in Step 13.1.

## Decision (preserved architecture)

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

## Workstation verification procedure (separate local option)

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

| Control | Hosted execution profile (workstation and deployed) |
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

The implementation offers self-service sign-in on a deployed app. The stock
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
automatic replay. Current ongoing activation rests on the explicit Step 13.1 risk decision above, not a general deployed security certification.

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
  start/reap were not independently observed at OS level on the deployment;
  Step 12.8 accepted the application-reported cleanup from the successful run.
  The blocked-gateway path retains offline coverage only. Linux kernels older than 5.3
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

### Historical pre-enablement acceptance requirements

This section preserves the original gates, not a new activation checklist.
Current disposition: Step 12.8 accepted the bounded deployed run and subsequent
disablement; Step 13.1 and the owner decision accepted the residual risks
described above. Hostile-Origin refusal and resource headroom were not proven
by that acceptance.

The original pre-enablement gates were independent review, then owner approval to create the OAuth
client, set secrets and deploy. On the deployed app verify: sign-in, refusal of
anonymous access to live execution, sign-out cancellation, WebSocket origin behaviour
(Community Cloud documents that it forces XSRF protection off, while Streamlit
documents that `[auth]` turns it on), absence of secrets in platform logs, the
Linux worker start and reap, memory headroom, and one separately authorized
real-provider run. Offline tests do not establish any of these.

## Historical zero-charge verification preflight (first-run authorization)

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
verified by this checklist alone. Step 12.8 records the later successful bounded run with the billing qualifications above.

Provider references: [model](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite),
[GenerateContent](https://aistudio.google.com/api-reference/generate-content),
[API keys](https://aistudio.google.com/docs/api-key),
[billing](https://ai.google.dev/gemini-api/docs/billing).
