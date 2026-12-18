# Module 6 User Guide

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


## Multi-Agent Systems & Orchestration — Reviewer Walkthrough

This guide provides a practical review path through the Module 6 Streamlit cockpit.

Module 6 demonstrates multi-agent orchestration and bounded engineering controls with:

- LangGraph
- CrewAI
- Google ADK
- sequential, parallel, hierarchical, coordinator-worker, and distributed execution patterns
- application-owned workflow contracts and authority
- bounded cost and reliability controls
- real local Ollama inference for a trusted private operator
- LangSmith AI/agent tracing
- OpenTelemetry → Collector → Prometheus → Grafana operational observability
- explicit evidence classifications that separate deterministic, synthetic, real-local, recorded, and current evidence

The public reviewer deployment is intentionally deterministic and no-key. Hosted BYOK is available to signed-in users under the owner-approved limits below.

A focused first review takes about 15–20 minutes.

---

## 1. What You Need

### Public reviewer path

For the public deployed cockpit, you need only:

- a modern browser
- the deployed Streamlit URL

No provider key is required.

The public deployment supports:

- Guide
- Deterministic Demo
- recorded Operations evidence
- explicit current-host Operations checks
- recorded LangSmith evidence
- explicit current LangSmith inspection posture
- Implementation Evidence

The public deployment does **not** enable the private-local Ollama runtime. Hosted Live BYOK is a separate signed-in option.

### Local deterministic review

For local zero-key use:

- Python 3.12
- this repository
- `uv`
- dependencies already available for offline synchronization

### Local Ollama review

The real-local live path is for a trusted private operator only.

It requires:

- local execution through the private launcher
- Ollama available on the operator's machine
- the application-owned trusted runtime capability
- a fresh explicit authorization for each run

Local Ollama requires no provider key.

### Hosted Live BYOK review

Use the separate trusted-workstation launcher and a Gemini API key from your
own Google project, or sign in to an enabled deployment with a verified Google
account. Review the [hosted run instructions and current acceptance
status](adr/009-hosted-byok-workstation.md) before authorizing inference.

For the existing hosted app:

1. Open **Live BYOK** and sign in with Google using an account with verified email.
2. Select `gemini` / `gemini-3.5-flash-lite` and review the displayed bounds.
3. Confirm your own project's billing tier and quota. Enter your Gemini key
   directly into the masked application form; never put it in task text or chat.
4. Use synthetic, non-sensitive task text, confirm the authorization checkbox
   and select **Authorize and run once**. Key entry alone does not start a run.
5. Inspect role outcomes, transitions, calls, tokens, duration and cleanup.
   Submission clears the key field. **Cancel hosted run** requests cancellation;
   already dispatched requests can still complete or incur charges. Failure
   does not trigger retries, repairs or fallback. Any later run requires fresh
   explicit authorization; do not rerun merely to obtain better evidence.

---

## 2. Launch the Cockpit

From the repository root:

```powershell
uv sync --locked --offline
uv run --locked --offline python module-06/run_console.py
```

Open the loopback URL printed by the launcher, normally:

`http://127.0.0.1:8501`

The current cockpit has seven tabs:

1. **Guide**
2. **Deterministic Demo**
3. **Local Ollama**
4. **Live BYOK**
5. **Operations**
6. **LangSmith Tracing**
7. **Implementation Evidence**

The **Guide** tab is the recommended starting point.

Nothing executes, queries, or delivers merely because the page is rendered.

---

## 3. Understand the Evidence Classes

Module 6 deliberately separates evidence types.

### Deterministic demo

A real orchestration runtime executes with deterministic agents.

This can prove:

- scheduling
- graph structure
- validated hand-offs
- bounded execution
- local trace creation
- role ordering
- worker cleanup
- application-owned contracts

It does **not** prove model reasoning or live inference.

### Synthetic offline

The canonical workflow executes through a fixed synthetic gateway.

This can prove:

- the accepted workflow path
- validated role content
- accounting contracts
- bounded repair behavior
- local observation projection

It does **not** prove LLM inference.

### Local provider execution

A trusted-local workflow executes with real local inference through Ollama.

This is genuine real-local model execution.

It does not by itself prove:

- model quality
- hosted-provider support
- hosted deployment
- LangSmith delivery

### Recorded historical evidence

Preserved evidence from an accepted earlier run.

Recorded evidence is never presented as if it were a fresh current-host observation.

### Fresh execution

Evidence generated by an action taken in the current session or current host posture.

### `service_read`

A recorded LangSmith trace was programmatically read back from the service.

### `unverified_write`

A LangSmith delivery write received an accepted response, but no programmatic service read-back established that event.

These two delivery classifications must not be merged into a generic “delivered” claim.

---

# Walkthrough 1 — Orientation in the Guide Tab

## Goal

Understand the system before running anything.

## Steps

1. Open **Guide**.
2. Read:
   - what the module demonstrates;
   - how to explore the cockpit tabs;
   - the deterministic-vs-live distinction;
   - evidence and deployment boundaries.
3. Confirm the Guide states that rendering performs no:
   - model calls;
   - probes;
   - credential reads;
   - external telemetry delivery.

## Expected result

You should see explicit separation between:

- deterministic local demonstration
- separate trusted-local Ollama and signed-in hosted Gemini execution
- recorded historical observability evidence
- current-host checks
- implementation evidence

## What this demonstrates

The reviewer experience is itself designed around evidence provenance rather than presenting every capability as if it were live or current.

---

# Walkthrough 2 — Run a Deterministic Multi-Agent Demonstration

## Goal

Execute a real orchestration runtime without model inference or external delivery.

## Steps

1. Open **Deterministic Demo**.
2. Choose a demonstration.
3. Leave the synthetic task text or replace it with non-sensitive sample text.
4. Start with:
   - **Step budget:** `8`
   - **Deadline:** `30000` ms
5. Press **Run demonstration**.
6. Inspect:
   - outcome;
   - workflow ID;
   - task ID;
   - application-validated evidence;
   - local trace;
   - root span;
   - validated role order;
   - worker PID evidence where applicable;
   - model-call and external-call counts.

## Expected result

A successful run should produce a validated local result with:

- evidence class `deterministic_demo`
- source `fresh_execution`
- zero model calls
- zero external calls
- local trace/span evidence

The exact role structure depends on the selected demonstration.

## What this demonstrates

This proves real runtime scheduling and application validation without relying on live model inference.

It does not prove:

- model reasoning;
- hosted execution;
- remote telemetry delivery;
- production capacity.

---

# Walkthrough 3 — Compare Orchestration Patterns

## Goal

Inspect how different multi-agent coordination patterns behave behind the same application-owned contracts.

## Recommended demonstrations

Use the **Deterministic Demo** tab to review:

- sequential orchestration
- parallel orchestration
- hierarchical orchestration
- coordinator-worker orchestration
- CrewAI collaboration
- Google ADK orchestration
- distributed local workers

## Expected evidence

Depending on the selected path, inspect:

- validated role order
- fan-out/fan-in behavior
- synchronization points
- coordinator/worker boundaries
- shared validated context
- worker PIDs
- worker reaping
- final application-owned result contracts

## What this demonstrates

Module 6 does not treat orchestration frameworks as the authority boundary.

LangGraph, CrewAI, and Google ADK are runtime implementations behind application-owned:

- workflow contracts
- authority
- policy
- cost controls
- evidence
- telemetry semantics

---

# Walkthrough 4 — Verify LangGraph Execution

## Goal

See genuine graph orchestration rather than a UI simulation.

## Steps

1. Run a LangGraph-based demonstration.
2. Inspect the result and local trace.
3. Open **Implementation Evidence**.
4. Expand the LangGraph section.

## Expected result

The implementation evidence should show genuine graph topology compilation and execution through the native scheduler.

The parallel topology uses fan-out/fan-in structure and synchronization.

## What this demonstrates

The orchestration path is implemented with LangGraph itself, while the application retains contract validation and evidence semantics.

---

# Walkthrough 5 — Verify CrewAI Execution

## Goal

Inspect role-based collaboration through genuine CrewAI primitives.

## Steps

1. Run the CrewAI deterministic demonstration.
2. Inspect role order and validated context.
3. Open **Implementation Evidence**.
4. Expand the CrewAI section.

## Expected result

The evidence should show genuine CrewAI objects such as:

- `BaseAgent`
- `Task`
- `Crew`

with model execution disabled for the deterministic reviewer path.

## What this demonstrates

CrewAI owns collaborative task scheduling while application-owned contracts validate the workflow state, role order, context, and result.

---

# Walkthrough 6 — Verify Google ADK Execution

## Goal

Inspect genuine Google ADK workflow/session execution.

## Steps

1. Run the Google ADK deterministic demonstration.
2. Inspect role sequencing and result evidence.
3. Open **Implementation Evidence**.
4. Expand the Google ADK section.

## Expected result

The accepted implementation should use native Google ADK workflow, agent, runner, and session primitives.

## What this demonstrates

Google ADK is genuinely used as an orchestration runtime rather than imitated through application-only code.

The deterministic path still performs no model inference.

---

# Walkthrough 7 — Exercise Failure Controls

## Goal

Verify that invalid or over-budget work fails closed.

## Steps

1. Open **Deterministic Demo**.
2. Expand **Execution bounds and failure demonstrations**.
3. Try:
   - a graph with a step budget of `1`;
   - a very short deadline;
   - out-of-range control values.
4. Observe the resulting denial or timeout behavior.

## Expected result

The application should:

- reject invalid input rather than silently clamp it;
- report bounded failure;
- avoid automatic retry;
- avoid automatic fallback;
- preserve earlier valid results without presenting them as the result of the failed submission.

## What this demonstrates

Execution authority and safety policy remain application-owned.

The system does not reinterpret invalid input into a supposedly successful run.

---

# Walkthrough 8 — Run the Synthetic Canonical Workflow

## Goal

Exercise the accepted Researcher → Analyst → Critic workflow through the canonical supervised path without model inference.

## Steps

1. Stay on **Deterministic Demo**.
2. Find **Canonical live workflow (synthetic)**.
3. Enter non-sensitive sample text.
4. Press **Run live workflow demonstration**.
5. Inspect:
   - researcher findings;
   - analyst assessment;
   - support witnesses;
   - critic verdict;
   - advisory rationale;
   - model-call count;
   - repair attempts;
   - token-accounting fields;
   - transport retries;
   - local trace;
   - per-role observations;
   - LangSmith/OTel/metrics projections.

## Expected result

A successful run should be classified as:

- canonical live demonstration;
- provenance `synthetic_offline`;
- delivery `not_sent`.

Synthetic gateway text is model-shaped text but not evidence of model reasoning.

## What this demonstrates

The canonical workflow, role validation, accounting, repair, and observation pipeline can execute end-to-end without invoking a model.

It does not prove:

- live inference;
- hosted execution;
- external telemetry delivery;
- model quality.

---

# Walkthrough 9 — Run the Local Scaling Benchmark

## Goal

Inspect bounded local concurrency behavior without turning one machine-specific run into a production-capacity claim.

## Steps

1. On **Deterministic Demo**, find **Local scaling benchmark**.
2. Select a benchmark profile.
3. Press **Run scaling benchmark**.
4. Inspect:
   - requested vs completed workflows;
   - wall time;
   - throughput;
   - median duration;
   - peak in-flight work;
   - overlap;
   - speedup vs cap 1;
   - workers reaped;
   - invariant status;
   - host details.

## Expected result

A valid report should show that:

- each workflow completed and was revalidated;
- each admission cap was respected;
- workers were cleaned up.

## What this demonstrates

This is deterministic, local, bounded, single-host scaling evidence.

It is **not** evidence of:

- production capacity;
- cloud scale;
- remote-cluster scale;
- typical portable performance;
- an SLA.

---

# Walkthrough 10 — Inspect Local Ollama

## Goal

Understand the trusted-local live boundary and the public fail-closed posture.

## Public or stock launcher behavior

Open **Local Ollama**.

### Expected result

The public/stock posture should report local live as unavailable because no trusted private-operator capability was supplied.

No readiness probe, credential lookup, or provider call should occur merely by opening the tab.

### What this proves

Hosted BYOK is owner-authorized; the private-local Ollama path remains unavailable to public visitors.

A public visitor cannot spend the operator's local compute or use an operator credential.

---

## Trusted-local live execution

A trusted operator can use the separate private launcher:

`module-06/run_local_live.py`

This serves `private_local_app.py` on loopback and injects the trusted application-owned runtime capability.

Each live run still requires:

- explicit operator action;
- a fresh `LiveAuthorization`;
- the fixed NORMAL execution profile;
- bounded model-call count;
- bounded repair count;
- zero automatic retries;
- concurrency `1`.

### Expected result

With the trusted runtime and local Ollama available, the workflow can execute real local inference and return validated role/call/timing/cleanup evidence.

### What this demonstrates

The control plane is:

explicit intent → fresh authority → bounded canonical workflow → local model → validated result → sanitized evidence → local observability projection

It does not prove:

- model quality;
- hosted-provider support;
- public live capability;
- automatic LangSmith delivery.

---

# Walkthrough 11 — Review Recorded Real-Local Runs

## Goal

Distinguish current execution from preserved historical evidence.

On **Local Ollama**, expand:

**Recorded historical real-local runs (not current)**

You should see accepted historical classifications including:

- Run 3 — out-of-policy observation
- Run 4 — authorized real-local verification
- Run 5 — live-model LangSmith projection

## Important boundary

These records are historical.

They must never substitute for the outcome of a current failed run.

The documentation treats four recorded real runs as a floor, not as proof of the total number of real runs ever performed.

---

# Walkthrough 12 — Inspect Operational Observability

## Goal

Understand the local OpenTelemetry → Collector → Prometheus → Grafana pipeline.

Open **Operations**.

You should see two distinct evidence areas.

---

## A. Recorded verification

The accepted local pipeline verification records:

- OpenTelemetry instrumentation
- Collector ingestion
- Prometheus metrics
- three alert rules
- provisioned Grafana dashboard
- 14 of 14 workflows verified in the accepted local run

This is recorded historical evidence.

It is not a current health probe.

---

## B. Fresh current-host check

Press:

**Check current local observability stack**

The check is read-only and allowlisted to:

- `127.0.0.1:9090` Prometheus
- `127.0.0.1:3000` Grafana

It performs:

- one bounded attempt;
- no retries;
- no polling;
- no background refresh.

### Expected result locally

If the stack is running, current values may be shown.

### Expected result on the public deployment

The stack should report unavailable on the deployed host.

That is the correct evidence, not a failure of the module.

### What this demonstrates

The application distinguishes:

- historical local verification
- current-host observability state

It does not claim:

- hosted Prometheus;
- public Grafana;
- production telemetry;
- SLA health.

---

# Walkthrough 13 — Inspect LangSmith Evidence

## Goal

Understand AI/agent tracing evidence without collapsing delivery classifications.

Open **LangSmith Tracing**.

You should see two recorded deliveries.

### Deterministic delivery verification

This accepted record has `service_read` evidence.

That means the service returned the recorded root run under the accepted read contract.

### Live-model LangSmith delivery

Run 5 remains `unverified_write`.

That means:

- the write was accepted;
- no programmatic read-back established that event;
- it must not be promoted to `service_read`.

## Current LangSmith check

Press:

**Check current LangSmith evidence**

### Expected result in the stock/public posture

Unavailable.

The page supplies no trusted read capability, so no service read is attempted.

No credential is read from any store.

## What this demonstrates

LangSmith is the specialist AI/agent tracing boundary, but recorded service-read evidence and unverified writes remain separately classified.

---

# Walkthrough 14 — Inspect Implementation Evidence

## Goal

Review architecture-to-code proof without mistaking source excerpts for runtime evidence.

Open **Implementation Evidence**.

Review the sections for:

- LangGraph
- CrewAI
- Google ADK
- LangSmith
- OpenTelemetry / OTLP delivery

## Expected result

Each section should name:

- the requirement;
- the technology;
- the source file/function;
- a curated source excerpt;
- what the excerpt proves;
- what it does not prove.

## What this demonstrates

The cockpit can show implementation structure without pretending a source excerpt proves:

- current external service state;
- runtime delivery;
- hosted production scale.

---

# Security and Trust Boundaries

A reviewer should be able to verify all of the following:

- model output is untrusted data;
- user text is untrusted data;
- provider output is untrusted data;
- orchestration frameworks do not grant themselves application authority;
- execution policy, budgets, evidence, and telemetry semantics are application-owned;
- the deterministic public path is keyless;
- hosted BYOK requires Google sign-in, the user's own key and per-run authorization;
- trusted-local live requires a separately injected capability;
- local live requires explicit operator action;
- each live run requires a fresh single-use authorization;
- no approval is remembered;
- rerenders never execute;
- no automatic retries occur in the accepted live profile;
- public deployment cannot execute the operator's local live path;
- hosted BYOK accepts a single-use provider key through a masked form, only
  from the workstation launcher or an owner-authorized sign-in. Anonymous
  visitors get no key entry;
- credential presence never grants execution authority;
- no automatic LangSmith write occurs from page rendering;
- no automatic Operations query occurs from page rendering;
- untrusted workflow/model/user/tool/provider data does not flow into the one static `unsafe_allow_html` CSS block;
- the cockpit exposes no iframe/component surface for Grafana, Prometheus, or LangSmith.

These controls establish tested authority and trust boundaries.

They do not establish universal prompt-injection immunity or general production security certification. Hosted Google authentication and its accepted residual risks are described above.

---

# Cost and Reliability Controls

The separate Local Ollama NORMAL live profile uses:

- workflow budget: `200000 ms`
- per-call budget: `45000 ms`
- maximum model calls: `4`
- maximum repair attempts: `1`
- transport retries: `0`
- concurrency: `1`

Additional reliability controls include:

- explicit deadlines
- cancellation
- supervised child processes
- kill/reap behavior
- fail-closed denial
- no automatic fallback
- no automatic retry

The deterministic demonstrations also allow reviewers to exercise step-budget and deadline failures directly.

---

# Evidence and Deployment Boundaries

## Public deployment

Verified as a reviewer-facing Streamlit deployment.

It supports the deterministic/no-key cockpit.

It does **not** claim:

- unrestricted or anonymous live model execution;
- hosted Grafana;
- hosted Prometheus;
- production deployment;
- SLA;
- cloud scale;
- production capacity.

## Local operational observability

OpenTelemetry → Collector → Prometheus → Grafana was verified end-to-end locally.

The accepted local verification recorded:

- 14 of 14 workflows
- 3 alert rules loaded
- Grafana dashboard provisioned

The Collector has a metrics pipeline only.

Traces and logs have no storage backend in this operational stack.

## LangSmith

LangSmith is separately used for AI/agent tracing.

One deterministic delivery has `service_read` verification.

Run 5 remains `unverified_write`.

## Real-local execution

Real local model execution through Ollama is genuine evidence of local provider execution.

It does not establish hosted-provider execution or model-quality claims.

---

# Verification

Run the focused Module 6 suite offline from the repository root:

```powershell
uv run --locked --offline pytest module-06/tests -q
```

Accepted release evidence records:

- annotated release: `v0.6.0-module-6`
- all 26 source requirements reconciled as `Verified with limitation`
- Module 6 automated suite: `2807 passed`
- separate targeted UI/semantic subset: `236 passed`
- the `236` subset is **not** additive to the `2807` suite total

The test suite is offline.

Use the repository's accepted verification and project-status documentation for exact release evidence.

---

# Common Problems

## Live / BYOK is unavailable

Local Ollama requires its private launcher. For hosted Live BYOK, sign in with Google; if the owner has disabled it, no key form is offered.

Use the trusted private launcher only if you intentionally want real-local execution.

## Opening Local Ollama does not probe Ollama

Correct.

The tab does not perform readiness probing just because it renders.

## The public deployment cannot see my local Prometheus/Grafana

Correct.

`localhost` means the machine hosting the Streamlit application.

A public deployment cannot inspect services on your personal workstation.

## The Operations check says unavailable

That is an honest fresh current-host result.

It does not invalidate the recorded local pipeline verification.

## LangSmith current check says unavailable

Expected in the stock/public posture.

No trusted read capability is supplied, so no read is attempted.

## A recorded LangSmith write says `unverified_write`

That is intentional.

A successful write response is not equivalent to a service-read confirmation.

## A first synthetic canonical run reaches the deadline

The application notes that local child-process warm-up can affect a first run.

Retry manually if appropriate.

No automatic retry occurs.

## A deterministic run reports zero model calls

Expected.

The deterministic reviewer paths use real orchestration runtimes with deterministic agents and no model inference.

## The benchmark shows speedup

Treat it as machine-specific local evidence only.

Speedup is not the pass criterion and should not be generalized into a production-capacity claim.

---

# Suggested 15-Minute Reviewer Path

1. **Guide**
   - Read the evidence/deployment boundaries.

2. **Deterministic Demo**
   - Run one LangGraph coordinator-worker demonstration.
   - Inspect evidence, role order, local trace, and zero model/external-call counts.

3. **Orchestration comparison**
   - Run one CrewAI demo.
   - Run one Google ADK demo.
   - Compare the application-owned result contracts.

4. **Failure controls**
   - Trigger a step-budget denial or short deadline.

5. **Synthetic canonical workflow**
   - Run Researcher → Analyst → Critic with the synthetic gateway.

6. **Operations**
   - Read recorded local verification.
   - Run the current-host check and interpret unavailable honestly if the stack is absent.

7. **LangSmith Tracing**
   - Compare `service_read` with `unverified_write`.

8. **Implementation Evidence**
   - Inspect the framework and observability source excerpts.

9. **Optional trusted-local review**
   - Only on your own trusted machine, use the private live launcher and real local Ollama path.

---

# What to Look For

A successful review should make these properties visible:

- multiple orchestration frameworks share application-owned contracts;
- deterministic runs use real runtime scheduling without model inference;
- role hand-offs are validated;
- parallel work synchronizes before aggregation;
- distributed execution produces genuine independent worker PIDs and cleanup evidence;
- budgets and deadlines are enforced;
- failures do not trigger silent retry/fallback;
- recorded evidence is never substituted for a failed current action;
- synthetic workflow evidence is never described as model reasoning;
- live local inference requires trusted runtime capability plus fresh authorization;
- hosted BYOK requires Google sign-in, the user's own key and per-run authorization;
- historical and current observability evidence remain separate;
- LangSmith `service_read` and `unverified_write` remain separate;
- local Prometheus/Grafana verification is not represented as hosted production telemetry;
- implementation excerpts are not treated as proof of current runtime state;
- public deployment remains useful without credentials.

---

# Go Deeper

- [Module 6 README](../README.md)
- [Source Requirements](SOURCE_REQUIREMENTS.md)
- [Traceability](TRACEABILITY.md)
- [Project Status](PROJECT_STATUS.md)
- [Architecture](ARCHITECTURE.md)
- [Security](SECURITY.md)
- [Cost Governance](COST_GOVERNANCE.md)
- [Observability](OBSERVABILITY.md)
- [Operations Console](OPERATIONS_CONSOLE.md)
- [Reviewer Experience Contract](REVIEWER_EXPERIENCE_CONTRACT.md)
- [Scaling Benchmark](SCALING_BENCHMARK.md)
- [LangSmith Delivery](LANGSMITH_DELIVERY.md)
- [Canonical Live Workflow](CANONICAL_LIVE_WORKFLOW.md)
- [`app.py`](../app.py)
- [`src/multi_agent_orchestration/`](../src/multi_agent_orchestration/)
- [`tests/`](../tests/)
