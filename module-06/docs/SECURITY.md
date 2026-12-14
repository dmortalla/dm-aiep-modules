# Module 6 Security

## Status

Hosted Tier 1 admission and hourly quotas are process-local and reset on
restart; the human accepted residual overlap and empirical topology verification.
A separate watchdog enforces monotonic and wall-clock worker deadlines and
observes supervisor pipe loss without reading credential or protocol bytes. The
Linux branch has offline WSL termination coverage; deployed worker start/reap
remains unverified. The admission lease also uses both clocks. Lease expiry is
not proof of termination, including while a container is paused. An already
dispatched provider request may continue or be billed. Public live enablement
remains subject to deployed security acceptance.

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

## Hosted BYOK candidate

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

Before independently approving the deployed path, verify authenticated TLS and
WebSocket upgrade/origin enforcement, issuer and subject binding and
revocation on submit, caller/worker isolation across two concurrent identities,
secret-free proxy/WebSocket logs and crash records, role-restricted access to
results, replay and cancellation behavior, rate and concurrency limits per
identity and deployment, and network denial of private service destinations.
Verify that stock public settings and requests cannot inject either private
runtime. The public enablement decision and the separately authorized provider
test are tracked in [ADR-009](adr/009-hosted-byok-workstation.md).
