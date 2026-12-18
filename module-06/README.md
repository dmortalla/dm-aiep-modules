# Module 6 — Multi-Agent Systems & Orchestration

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


![Python 3.12](https://img.shields.io/badge/Python-3.12-blue)
![pytest](https://img.shields.io/badge/tests-pytest-brightgreen)
![Ruff](https://img.shields.io/badge/code%20quality-Ruff-brightgreen)
![Pydantic](https://img.shields.io/badge/validation-Pydantic-blueviolet)
![LangGraph](https://img.shields.io/badge/orchestration-LangGraph-1C3C3C)
![CrewAI](https://img.shields.io/badge/orchestration-CrewAI-FF5A50)
![Google ADK](https://img.shields.io/badge/orchestration-Google%20ADK-4285F4)
![LangSmith](https://img.shields.io/badge/AI%20tracing-LangSmith-1C3C3C)
![OpenTelemetry](https://img.shields.io/badge/telemetry-OpenTelemetry-425CC7)
![Prometheus](https://img.shields.io/badge/metrics-Prometheus-E6522C)
![Grafana](https://img.shields.io/badge/dashboards-Grafana-F46800)
![Ollama](https://img.shields.io/badge/local%20inference-Ollama-lightgrey)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B)

## Executive Summary

**What.** Module 6 is a multi-agent orchestration system with evidence-backed engineering controls that demonstrates sequential, parallel, hierarchical, coordinator-worker, collaborative, and distributed execution patterns across LangGraph, CrewAI, and Google ADK.

**How.** Application-owned contracts control authority, policy, cost, evidence, and telemetry semantics while orchestration frameworks remain interchangeable runtime implementations behind those boundaries. Deterministic agents provide a zero-key reviewer path; a separate trusted-local path supports real local Ollama inference.

**Why.** Multi-agent systems need more than framework demos. They need explicit authority boundaries, validated hand-offs, bounded execution, cost controls, failure semantics, evidence provenance, observability, and reviewer-visible proof.

**Proof.** The accepted implementation includes genuine LangGraph, CrewAI, and Google ADK orchestration; supervised distributed worker execution; bounded local scaling evidence; LangSmith AI/agent tracing; OpenTelemetry → Collector → Prometheus → Grafana operational observability; real-local Ollama execution; an independently accepted release; and a deployed seven-tab Streamlit reviewer cockpit.

---

## Start Here / Reviewer Path

### Public reviewer path

Open the deployed Streamlit cockpit:

**https://dm-aiep-modules-module-06.streamlit.app**

Recommended review order:

1. **Guide** — understand evidence classes, trust boundaries, and deployment limits.
2. **Deterministic Demo** — run a real orchestration path with deterministic agents and no model inference.
3. **Local Ollama / Live BYOK** — distinguish trusted-local inference from hosted BYOK with Google sign-in and per-run authorization.
4. **Operations** — compare recorded local telemetry verification with a fresh current-host check.
5. **LangSmith Tracing** — compare `service_read` with `unverified_write`.
6. **Implementation Evidence** — inspect curated architecture-to-code proof for the major frameworks and observability boundaries.

For detailed hands-on walkthroughs, expected results, failure exercises, and evidence interpretation, use the [User Guide](docs/USER_GUIDE.md).

### Reviewer posture

The anonymous reviewer path is intentionally:

- deterministic;
- keyless;
- useful without external services;
- fail-closed for anonymous hosted inference;
- explicit about recorded vs fresh evidence.

Nothing executes, queries, or delivers merely because the page renders.

---

## Key Capabilities

| Capability | Evidence / reviewer surface |
| --- | --- |
| Sequential, parallel, hierarchical, and coordinator-worker orchestration | LangGraph deterministic demonstrations |
| Collaborative multi-agent task execution | CrewAI deterministic demonstration |
| Native delegated workflow/session execution | Google ADK deterministic demonstration |
| Distributed orchestration | Independent local worker processes with serialized IPC, start barrier, worker PIDs, and reaping evidence |
| Canonical Researcher → Analyst → Critic workflow | Synthetic offline, trusted-local Ollama and bounded hosted Gemini paths |
| Validated hand-offs and workflow-scoped state | Typed immutable contracts revalidated at each boundary |
| Bounded autonomy | Step budgets, deadlines, cancellation, bounded repair, zero automatic retry in accepted live profile |
| Local scaling evidence | Opt-in bounded benchmark at admission caps 1, 2, and 4 |
| Real local inference | Trusted-local Ollama path |
| AI/agent tracing | LangSmith delivery/read-back evidence with explicit classifications |
| Operational observability | OpenTelemetry → Collector → Prometheus → Grafana, verified locally |
| Reviewer experience | Seven-tab Streamlit cockpit with built-in guidance and evidence labels |

### Evidence classes

Module 6 deliberately separates:

- `deterministic_demo`
- `synthetic_offline`
- `local_provider_execution`
- `hosted_provider_execution`
- `recorded_historical`
- `fresh_execution`
- `service_read`
- `unverified_write`

A recorded event never substitutes for a failed current action, and a successful write is never promoted to a service-read confirmation without evidence.

---

## Architecture

![Module 6 architecture](assets/architecture.png)

The application—not the model or orchestration framework—owns:

- execution authority;
- workflow policy;
- typed contracts;
- cost and deadline limits;
- evidence classification;
- telemetry semantics.

Model, provider, user, and tool text are untrusted data.

### Runtime roles

- **LangGraph** — graph topology compilation and native async scheduling.
- **CrewAI** — collaborative task scheduling through genuine CrewAI primitives.
- **Google ADK** — native workflow, agent, session, runner, and event execution.
- **Ollama** — trusted-local real model inference.
- **LangSmith** — specialist AI/agent trace delivery and verification boundary.
- **OpenTelemetry stack** — operational metrics collection and dashboarding.

---

## Technology Stack

| Area | Technology |
| --- | --- |
| Language | Python 3.12 |
| Validation / contracts | Pydantic |
| Graph orchestration | LangGraph |
| Collaborative agents | CrewAI |
| Agent runtime | Google Agent Development Kit (ADK) |
| Local inference | Ollama |
| AI/agent tracing | LangSmith |
| Operational telemetry | OpenTelemetry / OTLP |
| Metrics collection | OpenTelemetry Collector |
| Metrics store / alerting | Prometheus |
| Dashboards | Grafana |
| Reviewer UI | Streamlit |
| Quality | Ruff, pytest, compileall |
| Packaging / execution | `uv` |

The reviewer cockpit does not iframe or embed Grafana, Prometheus, or LangSmith. It curates their accepted evidence natively while preserving each system's specialist role.

---

## Production-Grade Engineering

### Application-owned control plane

Framework execution sits behind stable application contracts. Runtime-specific behavior cannot silently redefine:

- authority;
- task identity;
- workflow scope;
- evidence classification;
- cost policy;
- telemetry semantics.

### Bounded execution

The accepted NORMAL trusted-local profile uses:

- workflow budget: `200000 ms`;
- per-call budget: `45000 ms`;
- maximum model calls: `4`;
- maximum repair attempts: `1`;
- transport retries: `0`;
- concurrency: `1`.

Additional controls include:

- explicit step budgets;
- deadlines;
- cancellation;
- supervised child processes;
- kill/reap cleanup;
- fail-closed denial;
- no automatic fallback;
- no automatic retry.

### Distributed execution

Distributed demonstrations use independent local worker processes with:

- serialized IPC;
- explicit start barrier;
- process identity evidence;
- bounded supervision;
- cleanup and reaping evidence.

This establishes local process distribution, not remote-cluster or cloud distribution.

### Scaling evidence

The local scaling benchmark evaluates bounded admission caps and validates:

- requested vs completed workflows;
- peak concurrency;
- worker cleanup;
- workflow invariants.

Speedup is not a pass criterion and is not generalized into a production-capacity claim.

### Reviewer-visible proof

The Streamlit cockpit exposes:

- runnable deterministic workflows;
- failure controls;
- evidence provenance;
- historical vs current-state distinctions;
- recorded vs externally verified observability;
- curated source evidence.

Business and orchestration logic remain outside the presentation layer.

---

## Security and Trust Boundaries

### Deterministic public posture

The anonymous deployed reviewer path is:

- no-key;
- deterministic;
- no anonymous live model execution;
- no automatic external telemetry delivery.

### Trusted-local live posture

Real local inference is available only through the separate private-local launcher and trusted runtime capability.

The Local Ollama UI does not accept provider secrets; hosted BYOK uses a masked, single-use key form after Google sign-in.

Each real-local Ollama run requires:

- explicit operator action;
- fresh single-use `LiveAuthorization`;
- bounded execution under the fixed NORMAL profile.

Credential presence never grants authority.

### Hosted live sign-in boundary

Anonymous hosted inference is unavailable; signed-in hosted BYOK is owner-authorized.

Google sign-in gates hosted BYOK. A public visitor cannot execute the operator's private-local live path.

### Untrusted data

User, model, provider, workflow, and tool text are data, not authority.

No untrusted value flows into the cockpit's one static `unsafe_allow_html` CSS surface.

### External observability boundaries

- no automatic LangSmith write on page render;
- no automatic Operations query on page render;
- current checks require explicit user action;
- current-host Operations checks are allowlisted to fixed loopback endpoints;
- LangSmith current inspection requires a separately supplied trusted read capability;
- recorded evidence is never substituted for missing fresh evidence.

These controls establish tested trust and authority boundaries; they do not claim universal prompt-injection immunity or formal production security certification.

---

## Testing and Verification

Module 6 verification is evidence-class aware.

### Accepted release evidence

- annotated release: `v0.6.0-module-6`
- all 26 source requirements reconciled as `Verified with limitation`
- Module 6 automated suite: **2807 passed**
- separate targeted UI/semantic subset: **236 passed**

The `236` subset is **not additive** to the `2807` suite total.

### Google ADK acceptance

The accepted Google ADK implementation genuinely executes Coordinator → Specialist → Validator using Google ADK 2.11.0 runtime primitives including application-owned custom agents, workflow/session execution, an in-memory runner, and event-driven orchestration.

### Local operational telemetry verification

The accepted local observability verification recorded:

- 14 of 14 workflows;
- 3 alert rules loaded;
- Grafana dashboard provisioned;
- OpenTelemetry → Collector → Prometheus → Grafana verified end-to-end locally.

The Collector runs a metrics pipeline only. Operational traces and logs do not have a storage backend in this stack.

### LangSmith evidence

Accepted evidence includes:

- one deterministic trace with `service_read` confirmation;
- Run 5 with `unverified_write` classification.

Those facts are intentionally not collapsed into a generic delivered state.

### Real-local evidence

Accepted historical real-local evidence includes separately classified runs such as:

- Run 3 — `out_of_policy_observation`
- Run 4 — authorized current-path real-local verification
- Run 5 — live-model LangSmith projection/delivery verification with `unverified_write`

Four recorded real runs are treated as a floor, not as a proven lifetime total.

---

## Run Locally

### Deterministic reviewer cockpit

From the repository root:

```powershell
uv sync --locked --offline
uv run --locked --offline python module-06/run_console.py
```

Open the loopback URL printed by the launcher, normally:

`http://127.0.0.1:8501`

Recommended first actions:

1. open **Guide**;
2. run one workflow on **Deterministic Demo**;
3. inspect evidence, role order, and local trace;
4. try a bounded failure;
5. review **Operations** and **LangSmith Tracing**;
6. finish with **Implementation Evidence**.

Use synthetic, non-sensitive text.

### Focused test suite

```powershell
uv run --locked --offline pytest module-06/tests -q
```

### Local Ollama

For a trusted private operator only:

`module-06/run_local_live.py`

This serves `private_local_app.py` on loopback and injects the trusted application-owned runtime capability.

Do not expose the private/local launcher publicly. It is not a public multi-user service and does not establish authentication, capacity, or SLA claims.

### Hosted Live BYOK

From the repository root, start the trusted-workstation cockpit with
`uv run --locked --offline python module-06/run_hosted_byok.py` and open
`http://127.0.0.1:8502`. **Live BYOK** runs the canonical LangGraph workflow
using an explicitly authorized Gemini API key from the user's Google project.
The seven-tab cockpit keeps both live actions unavailable in the stock
cockpit unless the deployment owner enables authorized sign-in for hosted
BYOK, now enabled by the owner on the existing deployment. See [ADR-009](docs/adr/009-hosted-byok-workstation.md) for instructions,
offline evidence, and the recorded deployed verification and current risk acceptance.

---

## Documentation / Deep Dives

- [User Guide](docs/USER_GUIDE.md) — hands-on reviewer walkthroughs, expected results, failure exercises, evidence labels, and troubleshooting
- [Source Requirements](docs/SOURCE_REQUIREMENTS.md)
- [Traceability](docs/TRACEABILITY.md)
- [Project Status](docs/PROJECT_STATUS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security](docs/SECURITY.md)
- [Cost Governance](docs/COST_GOVERNANCE.md)
- [Observability](docs/OBSERVABILITY.md)
- [Operations Console](docs/OPERATIONS_CONSOLE.md)
- [Reviewer Experience Contract](docs/REVIEWER_EXPERIENCE_CONTRACT.md)
- [Scaling Benchmark](docs/SCALING_BENCHMARK.md)
- [LangSmith Delivery](docs/LANGSMITH_DELIVERY.md)
- [Canonical Live Workflow](docs/CANONICAL_LIVE_WORKFLOW.md)
- [Portfolio README](../README.md)
- Source: [`src/multi_agent_orchestration/`](src/multi_agent_orchestration/), [`app.py`](app.py), [`tests/`](tests/)

Per-slice historical records under `docs/` may contain earlier planning terminology. For current requirement status, use [Traceability](docs/TRACEABILITY.md).

---

## Evidence and Limitations

| Area | Established evidence | Not established |
| --- | --- | --- |
| LangGraph | Genuine graph compilation/execution; deterministic scheduling; fan-out/fan-in and coordinator-worker behavior; one accepted bounded hosted Gemini workflow | General model quality or hosted capacity |
| CrewAI | Genuine CrewAI agent/task/crew scheduling with validated application contracts | Live model inference in the deterministic path |
| Google ADK | Genuine native ADK workflow/agent/session/runner execution | Hosted Google agent service deployment |
| Distributed execution | Independent supervised local worker processes, serialized IPC, PID and reaping evidence | Remote-host or cluster distribution |
| Canonical synthetic workflow | Validated Researcher → Analyst → Critic path, accounting, repair, local observation | LLM reasoning or provider execution |
| Ollama live | Genuine trusted-local model execution | Hosted-provider support or model-quality claims |
| Scaling | Bounded local single-host benchmark | Production capacity, cloud scale, SLA, portable performance |
| LangSmith | `service_read` for one deterministic trace; separate `unverified_write` for Run 5 | Universal delivery confirmation or current read capability in the public cockpit |
| OpenTelemetry stack | Local end-to-end metrics pipeline verified through Grafana | Hosted Grafana/Prometheus, production telemetry, trace/log storage |
| Public Streamlit | Deployed deterministic/no-key reviewer cockpit | General production readiness or unrestricted live execution |

Additional limitations:

- evidence is primarily local, single-host, and bounded;
- one benchmark sample on one workstation does not establish capacity;
- no production load test;
- no SLA;
- no cloud-scale claim;
- no persistent shared memory claim;
- no remote-host distribution claim;
- model output quality is not claimed;
- the live repair path remains unexercised;
- one live-execution timing test is retained as a known load-sensitive reliability observation for future hardening;
- hosted BYOK is bounded and subject to the accepted residual risks above;
- hosted Grafana and Prometheus are not claimed;
- production deployment is not claimed.

For the full six-system progression, see the [portfolio README](../README.md).

---

Developed from Techademy AI Engineering program requirements. Independent implementation and production-grade engineering enhancements.
