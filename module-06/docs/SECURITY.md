# Module 6 Security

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


## Status

Hosted Tier 1 admission and hourly quotas are process-local and reset on
restart; the human accepted residual overlap and empirical topology verification.
A separate watchdog enforces monotonic and wall-clock worker deadlines and
observes supervisor pipe loss without reading credential or protocol bytes. The
Linux branch has offline WSL termination coverage; deployed worker reaping is application-reported in Step 12.8, not independently measured at OS level. The admission lease also uses both clocks. Lease expiry is
not proof of termination, including while a container is paused. An already
dispatched provider request may continue or be billed. Ongoing hosted activation is owner-confirmed under the Step 13.1 risk acceptance above.

Initial production-grade threat model for Architecture B+.

## Core Trust Rule

External input, retrieved content, model output, agent output, tool output,
memory, runtime output, and remote telemetry responses are untrusted until
validated at the appropriate application boundary.

An LLM or agent may recommend an action. It does not acquire application
authority merely by recommending it.

## Trust Boundary

```mermaid
flowchart LR
    U[User / External Input] --> V[Input Validation]
    V --> O[Orchestration Domain]
    O --> R[Runtime Adapter]
    R --> M[Model / Agent Runtime]
    M --> X[Untrusted Runtime Output]
    X --> Z[Contract and Policy Validation]
    Z --> O
    O --> E[Validated Evidence / Result]
```

## Required Control Families

- typed input, state, task, result, and evidence contracts;
- capability allowlists;
- explicit authority boundaries;
- prompt-injection containment;
- bounded retries and iteration counts;
- timeouts and cancellation;
- concurrency and resource limits;
- output validation;
- state-transition validation;
- provider allowlisting;
- secret redaction;
- zero-key default startup;
- explicit authorization for billable execution;
- no unnecessary secret propagation into prompts or traces;
- trace and log redaction;
- safe error handling;
- denial and audit evidence;
- adversarial tests for expected attack paths.

## High-Priority Threats

1. Prompt injection altering privileged behavior.
2. Agent output forging authority or workflow state.
3. Cross-agent context poisoning.
4. Unbounded delegation loops.
5. Retry storms and runaway spend.
6. Tool or runtime capability escalation.
7. Secret leakage through logs, traces, prompts, UI, or errors.
8. Unsafe telemetry rendering or logging.
9. Distributed worker replay or duplicate execution.
10. Unsafe fallback behavior after provider or runtime failure.
11. Cross-run state contamination.
12. Public deployment exposing administrative or provider credentials.

## Authority Boundary

Model and agent output is data, not authority.

No model-generated field may directly:

- grant a capability;
- expand a provider allowlist;
- authorize spending;
- bypass validation;
- alter security policy;
- increase its own execution budget;
- mark its own evidence as trusted.

Privileged changes require application-owned policy and, where specified,
explicit human authorization.

## Operational Telemetry Boundary

OpenTelemetry instrumentation sends only allowlisted, redacted fields to the
Collector or compatible collection boundary outside domain logic. Prometheus
metrics must exclude credentials, prompts, sensitive payloads, user identifiers,
and uncontrolled labels. Bound label values, series count, and histogram buckets;
run/task/trace IDs and free-form error text belong in appropriately protected
evidence/reference channels, not metric labels.

Protect collection, scrape, query, and administration endpoints with restricted
network exposure and least privilege. Use authentication/authorization and
transport protection appropriate to local or hosted deployment; do not expose
local/admin endpoints publicly. Keep exporter and query credentials outside
source, logs, traces, and UI output. Collector configuration is operator-owned
and must not be modified by model output.

Application services validate remote metric responses and allowlisted Grafana/
LangSmith reference URLs before Streamlit renders curated information. Enforce
access to authorized workflows/aggregates; do not put secrets or sensitive
payloads in links. Telemetry responses never grant capabilities or spending
authority. Bound export and query work to prevent resource exhaustion, and
report stale/unavailable evidence explicitly. Redaction, cardinality, access,
and degraded-operation controls require implementation evidence before release.

## Security Evidence

A security claim is not complete until supported by evidence appropriate to
the risk.

Security tests must never be removed or weakened merely to obtain green status.

## Hosted BYOK boundary

By default the public entry point offers no key form and never embeds either
private runtime. Environment flags, provider credentials, browser headers and
visitor-controlled session state cannot enable hosted execution there. The one
exception is deliberate owner configuration: an OpenID Connect `[auth]` provider
plus an explicit single-process assertion in `[hosted_byok]` server secrets,
enforced on each full page rerun
with a verified, unexpired identity, a per-identity hourly quota and
cancellation when authorization is lost. See
[ADR-009](adr/009-hosted-byok-workstation.md).
Google subjects are not email-allowlisted. Admission limits are per process
and held in memory: one active run, five starts per identity and sixty starts
for all identities per rolling hour, with a bounded identity store that fails
closed. Restart clears them and separate processes do not share them.
Provider spend is the user's own project's, so these limits protect host
resources, not operator money; Community Cloud's per-app resource ceiling is
the platform bound, and its pages do not state whether an app is one process.
A shared coordinator is needed only if multi-process serving is observed.
The dedicated hosted launcher binds to `127.0.0.1:8502`, requires XSRF and
CORS protection and verifies the exact loopback Host and Origin before
injecting capability. It assumes a trusted single-user workstation. Do not
use it with a proxy, a port forward, a shared workstation or a public ingress.
The public test suite runs the stock page with credential-shaped canaries and
the private wrapper with an untrusted origin and checks both refuse key entry.

An explicit form submit and billing confirmation consume a server-issued form
bound to that session. The server rotates the form on submit and clear, refuses
expired, foreign and repeated forms, and acquires a process-wide slot before
creating run-scoped authority. The session holds attempt status and results.
The application clears the submitted widget value before dispatch. A one-use
credential is handed to the selected worker through its private stdin pipe.
The worker uses it only as the provider header, discards diagnostics and is
reaped after completion, timeout or cancellation. No shared key store,
environment variable, file, command-line argument, evidence field or URL
receives the key. Python and browser memory do not provide secure erasure.
Closing a tab may leave a submitted workflow running until the hard deadline.

Published evidence is payload-free. Validated role text is rendered as plain
text in its originating session. Provider diagnostics are reduced to closed
categories, and the adapter rejects echoed credentials before content reaches
the graph. LangSmith and OTel projections are local. The Gemini endpoint is
the only destination used by the hosted adapter.

For future assurance work, verify authenticated TLS and
WebSocket upgrade/origin enforcement, issuer and subject binding and
revocation on submit, caller/worker isolation across two concurrent identities,
secret-free proxy/WebSocket logs and crash records, role-restricted access to
results, replay and cancellation behavior, rate and concurrency limits per
identity and deployment, and network denial of private service destinations.
Verify that stock public settings and requests cannot inject either private
runtime. Historical enablement and provider-test gates, and their current disposition, are tracked in [ADR-009](adr/009-hosted-byok-workstation.md).
