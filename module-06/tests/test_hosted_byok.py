"""Hosted BYOK tests. The child adapter uses HTTPX MockTransport exclusively."""

import asyncio
import json
import os
import subprocess
import sys
import sysconfig
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import streamlit as st
from multi_agent_orchestration import (
    _live_gateway_worker as live_gateway_worker,
)
from multi_agent_orchestration import cockpit_byok, live_execution
from multi_agent_orchestration.canonical_workflow import (
    CanonicalWorkflowError,
    execute_canonical_workflow,
)
from multi_agent_orchestration.cockpit_byok import (
    HostedForm,
    HostedWorkstationRuntime,
    trusted_hosted_context,
)
from multi_agent_orchestration.contracts import GraphRole
from multi_agent_orchestration.hosted_gateway import GeminiGateway, RunCredential
from multi_agent_orchestration.hosted_policy import HOSTED_MODELS, hosted_budget
from multi_agent_orchestration.live_contracts import LiveAuthorization, ModelSelection
from multi_agent_orchestration.live_errors import LiveExecutionError
from multi_agent_orchestration.model_gateway import ModelRequest
from streamlit.testing.v1 import AppTest

MODULE = Path(__file__).resolve().parents[1]
KEY = "synthetic_hosted_test_key_8373941"
OTHER_KEY = "AQ.synthetic_hosted_test_key_other_8581"  # auth-key shape
(MODEL,) = HOSTED_MODELS["gemini"]
TASK = "Assess bounded workflow execution."
ROLE_OUTPUTS = {
    "RESEARCHER": {"findings": ["A <script> marker stays plain text."]},
    "ANALYST": {
        "assessment": "The finding supports bounded execution.",
        "supports": [1],
    },
    "CRITIC": {"advisory_verdict": "sound", "rationale": "The controls are bounded."},
}


def _selection():
    return ModelSelection(
        execution_class="hosted_model_inference", provider="gemini", model=MODEL
    )


def _http_reply(text, *, model=MODEL, output_tokens=3, stop="STOP"):
    return httpx.Response(
        200,
        stream=httpx.ByteStream(
            json.dumps(
                {
                    "modelVersion": model,
                    "candidates": [
                        {"finishReason": stop, "content": {"parts": [{"text": text}]}}
                    ],
                    "usageMetadata": {
                        "promptTokenCount": 5,
                        "candidatesTokenCount": output_tokens,
                        "thoughtsTokenCount": 1,
                    },
                }
            ).encode()
        ),
    )


def _mock_worker(log_path, scenario):
    """Test-only isolated wrapper; the production worker and gateway run as shipped."""
    from multi_agent_orchestration import _live_gateway_worker
    from multi_agent_orchestration.contracts import GraphRole
    from multi_agent_orchestration.live_contracts import role_schema

    async def respond(request):
        key = request.headers["x-goog-api-key"]
        assert key in (KEY, OTHER_KEY) and key not in str(request.url)
        assert (
            request.url
            == f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
        )
        assert key.encode() not in request.content
        data = json.loads(request.content)
        assert set(data) == {"contents", "generationConfig"}
        assert 0 < data["generationConfig"]["maxOutputTokens"] <= 1500
        prompt = data["contents"][0]["parts"][0]["text"]
        schema_role = GraphRole[prompt.split(". ", 1)[0].removeprefix("ROLE=")]
        assert data["generationConfig"]["responseJsonSchema"] == (
            role_schema(schema_role).model_json_schema()
        )
        if scenario == "isolation":
            expected = OTHER_KEY if "Second session task." in prompt else KEY
            assert key == expected
        role = prompt.split(". ", 1)[0].removeprefix("ROLE=")
        with Path(log_path).open("a", encoding="utf-8") as handle:
            handle.write(role + "\n")
        if scenario == "stall":
            await asyncio.Event().wait()
        if scenario == "invalid_key":
            return httpx.Response(
                400,
                stream=httpx.ByteStream(
                    json.dumps(
                        {
                            "error": {
                                "message": KEY,
                                "details": [{"reason": "API_KEY_INVALID"}],
                            }
                        }
                    ).encode()
                ),
            )
        if scenario == "rate_limited":
            return httpx.Response(429, stream=httpx.ByteStream(KEY.encode()))
        return _http_reply(
            "{}" if scenario == "malformed" else json.dumps(ROLE_OUTPUTS[role])
        )

    actual_client = httpx.AsyncClient

    def mock_client(**kwargs):
        assert kwargs["transport"] is None
        assert not kwargs["trust_env"] and not kwargs["follow_redirects"]
        return actual_client(**{**kwargs, "transport": httpx.MockTransport(respond)})

    httpx.AsyncClient = mock_client
    _live_gateway_worker.main()


@pytest.fixture
def offline_worker(monkeypatch, tmp_path):
    log = tmp_path / "roles.txt"
    original = asyncio.subprocess.create_subprocess_exec
    processes = []

    def install(scenario):
        async def spawn(*args, **kwargs):
            assert args[-3] == "hosted_gateway"
            assert KEY not in repr((args, kwargs)) and OTHER_KEY not in repr(
                (args, kwargs)
            )
            assert "GEMINI_API_KEY" not in kwargs["env"]
            bootstrap = (
                "import runpy,site,sys;site.addsitedir(sys.argv.pop(1));"
                "path,log,scenario=sys.argv[1:4];del sys.argv[1:4];"
                "runpy.run_path(path)['_mock_worker'](log,scenario)"
            )
            process = await original(
                sys._base_executable,
                "-I",
                "-c",
                bootstrap,
                sysconfig.get_path("purelib"),
                str(Path(__file__).resolve()),
                str(log),
                scenario,
                *args[-4:],
                **kwargs,
            )
            processes.append(process)
            return process

        monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
        return log, processes

    return install


def _submit(session, form=None, **overrides):
    args = dict(
        confirmed=True, provider="gemini", model=MODEL, api_key=KEY, instruction=TASK
    )
    return session.submit(session.form if form is None else form, **(args | overrides))


def _wait(predicate, seconds=12):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if result := predicate():
            return result
        time.sleep(0.02)
    pytest.fail("The bounded offline workflow did not reach the expected state.")


def _dashboard(file, *, origin="http://127.0.0.1:8502", monkeypatch):
    config = {
        "server.address": "127.0.0.1",
        "server.port": 8502,
        "server.enableCORS": True,
        "server.enableXsrfProtection": True,
        "client.showErrorDetails": "none",
    }
    get_option = st.get_option
    monkeypatch.setattr(st, "get_option", lambda key: config.get(key, get_option(key)))
    monkeypatch.setattr(
        st,
        "context",
        SimpleNamespace(headers={"Host": "127.0.0.1:8502", "Origin": origin}),
    )
    return AppTest.from_file(str(MODULE / file), default_timeout=30).run()


def test_public_and_wrong_origin_have_no_credential_widgets(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)
    monkeypatch.setenv("MODULE6_LIVE_ENABLED", "true")
    for file, origin in (
        ("app.py", "http://127.0.0.1:8502"),
        ("private_hosted_app.py", "https://untrusted.invalid"),
    ):
        at = _dashboard(file, origin=origin, monkeypatch=monkeypatch)
        assert not at.exception and not at.text_input
        assert at.button(key="local_live_run").disabled
        assert "hosted_session" not in at.session_state
        assert KEY not in str(at)


def test_cockpit_offline_submit_clears_key_and_renders_three_roles(
    monkeypatch, offline_worker, caplog
):
    monkeypatch.setenv("OTEL_SDK_DISABLED", "false")
    log, processes = offline_worker("success")
    at = _dashboard("private_hosted_app.py", monkeypatch=monkeypatch)
    tab = next(tab for tab in at.tabs if tab.label == "Live BYOK")
    assert not at.exception and not log.exists()
    assert at.button(key="local_live_run").disabled
    tab.text_input[0].set_value(KEY)
    tab.button(key="hosted_clear").click().run()
    tab = next(tab for tab in at.tabs if tab.label == "Live BYOK")
    assert tab.text_input[0].value == "" and not log.exists()
    tab.selectbox[1].select(MODEL)
    submitted_key_name = tab.text_input[0].key
    tab.text_input[0].set_value(KEY)
    tab.checkbox[0].check()
    next(b for b in tab.button if b.label == "Authorize and run once").click().run()
    assert not at.exception
    session = at.session_state.hosted_session
    view = _wait(lambda: session.status[1])
    assert view.outcome.value == "completed"
    assert view.terminal.facts.model_calls == 3
    assert view.terminal.facts.usage.model_dump() == {
        "input_tokens": 15,
        "output_tokens": 12,
    }
    assert view.result.evidence.accounting.cost_status == "user_provider_billing"
    assert view.terminal.facts.cleanup.value == "reaped"
    assert (view.langsmith, view.otel, view.metrics) == ("recorded",) * 3
    assert log.read_text().splitlines() == list(ROLE_OUTPUTS)
    assert len(processes) == 1 and processes[0].returncode is not None
    at.run()
    at.run()
    tab = next(tab for tab in at.tabs if tab.label == "Live BYOK")
    assert not at.exception
    assert tab.text_input[0].value == ""
    assert [part.label for part in tab.expander] == ["Researcher", "Analyst", "Critic"]
    assert "<script>" in tab.text[0].value
    assert not any("<script>" in str(item.value) for item in tab.markdown)
    assert KEY not in str(at) + repr(at.session_state) + repr(view) + caplog.text
    assert submitted_key_name not in at.session_state
    assert len(processes) == 1


def test_missing_forged_stale_replayed_and_cross_session_forms(monkeypatch):
    def no_spawn(*args, **kwargs):
        pytest.fail("A refused submission started a worker.")

    monkeypatch.setattr(threading.Thread, "start", no_spawn)
    runtime = HostedWorkstationRuntime()
    first, second = runtime.open_session(), runtime.open_session()
    assert _submit(first) == "unavailable"
    with trusted_hosted_context(runtime):
        initial = first.form
        assert _submit(second, initial, api_key=OTHER_KEY) == "stale_form"
        assert _submit(first, HostedForm(id=initial.id)) == "stale_form"
        assert _submit(first, initial, confirmed=False) == "authorization_refused"
        assert _submit(first, initial) == "stale_form"
        assert _submit(first, api_key="") == "invalid_key"
        assert _submit(first, api_key="invalid key\n") == "invalid_key"
        assert _submit(first, model="gemini-premium") == "authorization_refused"
        assert _submit(first, instruction=f"Use credential {KEY}") == "invalid_task"
        assert _submit(first, instruction="x" * 1501) == "invalid_task"
        old = first.form
        monkeypatch.setattr(time, "monotonic", lambda: old.created + 901)
        assert _submit(first, old) == "stale_form"
    assert first.status == second.status == (False, None)


@pytest.mark.parametrize(
    ("scenario", "category"),
    [
        ("invalid_key", "provider_authentication_failed"),
        ("rate_limited", "rate_limited"),
        ("malformed", "malformed_output"),
    ],
)
def test_provider_failures_stop_after_one_call(
    offline_worker, scenario, category, caplog
):
    log, processes = offline_worker(scenario)
    runtime = HostedWorkstationRuntime()
    first, second = runtime.open_session(), runtime.open_session()
    with trusted_hosted_context(runtime):
        assert _submit(first) is None
    result = _wait(lambda: first.status[1])
    assert result.category.value == category
    assert result.result is None and result.terminal.facts.model_calls == 1
    assert result.terminal.facts.usage.input_tokens is None or scenario == "malformed"
    assert result.terminal.facts.cleanup.value == "reaped"
    assert result.terminal.facts.repair_attempts == 0
    assert log.read_text().splitlines() == ["RESEARCHER"]
    assert len(processes) == 1 and processes[0].returncode is not None
    assert second.status == (False, None)
    assert KEY not in repr(result) + caplog.text


def test_active_run_rejects_repeat_and_cross_session_and_cancels(offline_worker):
    log, processes = offline_worker("stall")
    runtime = HostedWorkstationRuntime()
    first, second = runtime.open_session(), runtime.open_session()
    with trusted_hosted_context(runtime):
        consumed = first.form
        assert _submit(first, consumed) is None
        _wait(log.exists)
        assert _submit(first, consumed) == "stale_form"
        assert _submit(first) == "busy"
        assert _submit(second, api_key=OTHER_KEY) == "busy"
        second.cancel()
        assert first.status == (True, None)
        first.cancel()
    result = _wait(lambda: first.status[1])
    assert result.outcome.value == "cancelled" and result.result is None
    assert result.terminal.facts.cleanup.value == "reaped"
    assert log.read_text().splitlines() == ["RESEARCHER"]
    assert len(processes) == 1 and processes[0].returncode is not None
    assert second.status == (False, None)


def test_successive_sessions_use_their_own_key_and_retain_only_their_result(
    offline_worker,
):
    log, processes = offline_worker("isolation")
    runtime = HostedWorkstationRuntime()
    first, second = runtime.open_session(), runtime.open_session()
    with trusted_hosted_context(runtime):
        assert _submit(first) is None
        first_result = _wait(lambda: first.status[1])
        assert second.status == (False, None)
        assert (
            _submit(second, api_key=OTHER_KEY, instruction="Second session task.")
            is None
        )
        second_result = _wait(lambda: second.status[1])
    assert first_result.outcome.value == second_result.outcome.value == "completed"
    assert first_result.terminal.workflow_id != second_result.terminal.workflow_id
    assert first.status[1] is first_result and second.status[1] is second_result
    assert log.read_text().splitlines() == list(ROLE_OUTPUTS) * 2
    assert len(processes) == 2 and all(p.returncode is not None for p in processes)


def test_call_timeout_reaps_worker(offline_worker, monkeypatch):
    log, processes = offline_worker("stall")
    budget = hosted_budget().model_copy(update={"call_timeout_ms": 1000})
    monkeypatch.setattr(cockpit_byok, "hosted_budget", lambda: budget)
    monkeypatch.setattr(live_execution, "hosted_budget", lambda: budget)
    runtime = HostedWorkstationRuntime()
    session = runtime.open_session()
    with trusted_hosted_context(runtime):
        assert _submit(session) is None
    result = _wait(lambda: session.status[1])
    assert result.category.value == "timed_out"
    assert result.terminal.facts.cleanup.value == "reaped"
    assert result.terminal.facts.model_calls == 1
    assert log.read_text().splitlines() == ["RESEARCHER"]
    assert len(processes) == 1 and processes[0].returncode is not None


@pytest.mark.asyncio
async def test_canonical_cannot_route_hosted_without_credential_or_fixed_budget():
    auth = LiveAuthorization(
        mode="live-model", selection=_selection(), budget=hosted_budget()
    )
    with pytest.raises(CanonicalWorkflowError, match="not explicitly authorized"):
        await execute_canonical_workflow(TASK, authorization=auth)
    credential = RunCredential(KEY)
    auth = auth.model_copy(
        update={
            "budget": auth.budget.model_copy(
                update={"max_model_calls": 4, "max_repair_attempts": 1}
            )
        }
    )
    with pytest.raises(CanonicalWorkflowError, match="outside its hard bounds"):
        await execute_canonical_workflow(
            TASK, authorization=auth, credential=credential
        )
    assert credential.take() == ""


@pytest.mark.parametrize(
    ("case", "category"),
    [
        ("reflected", "unexpected_provider_failure"),
        ("escaped", "unexpected_provider_failure"),
        ("model_mismatch", "unexpected_provider_failure"),
        ("output_tokens", "output_too_large"),
        ("response_bytes", "output_too_large"),
        ("transport", "connection_failed"),
        ("service_error", "provider_service_failed"),
        ("redirect", "provider_service_failed"),
        ("no_balance", "provider_authorization_failed"),
    ],
)
@pytest.mark.asyncio
async def test_gateway_single_request_and_closed_failures(case, category, caplog):
    calls = []

    def respond(request):
        calls.append(request)
        if case == "transport":
            raise httpx.ConnectError(KEY)
        if case == "service_error":
            return httpx.Response(503, stream=httpx.ByteStream(KEY.encode()))
        if case == "redirect":
            return httpx.Response(
                307, headers={"Location": "https://untrusted.invalid"}
            )
        if case == "no_balance":
            return httpx.Response(402, stream=httpx.ByteStream(KEY.encode()))
        if case == "response_bytes":
            return httpx.Response(200, stream=httpx.ByteStream(b"x" * 65_001))
        text = json.dumps({"findings": [KEY + "."]})
        if case == "escaped":
            text = text.replace(KEY[0], "\\u0073", 1)
        elif case in ("output_tokens", "model_mismatch"):
            text = '{"findings":["A synthetic response."]}'
        return _http_reply(
            text,
            output_tokens=1500 if case == "output_tokens" else 3,
            model="another-model" if case == "model_mismatch" else MODEL,
        )

    gateway = GeminiGateway(KEY, transport=httpx.MockTransport(respond))
    request = ModelRequest(
        selection=_selection(),
        role=GraphRole.RESEARCHER,
        prompt=TASK,
        max_output_tokens=1500,
        max_reply_bytes=12000,
        timeout_ms=2000,
    )
    with pytest.raises(LiveExecutionError) as failure:
        await gateway.complete(request)
    assert failure.value.category.value == category
    assert KEY not in str(failure.value) + caplog.text
    assert failure.value.__context__ is None
    assert len(calls) == 1 and KEY not in str(calls[0].url)
    assert calls[0].headers["x-goog-api-key"] == KEY
    assert KEY.encode() not in calls[0].content


@pytest.mark.asyncio
async def test_thought_signature_only_part_is_ignored():
    body = {
        "modelVersion": MODEL,
        "candidates": [
            {
                "finishReason": "STOP",
                "content": {"parts": [{"text": "{}"}, {"thoughtSignature": "opaque"}]},
            }
        ],
    }
    gateway = GeminiGateway(
        KEY,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, stream=httpx.ByteStream(json.dumps(body).encode())
            )
        ),
    )
    reply = await gateway.complete(
        ModelRequest(
            selection=_selection(),
            role=GraphRole.RESEARCHER,
            prompt=TASK,
            max_output_tokens=1500,
            max_reply_bytes=12000,
            timeout_ms=2000,
        )
    )
    assert reply.text == "{}" and reply.usage.output_tokens is None


OWNER = "reviewer@example.test"
SECRETS = {
    "auth": {
        "cookie_secret": "synthetic",
        "client_id": "synthetic",
        "client_secret": "synthetic",
        "redirect_uri": "https://example.test/oauth2callback",
        "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration",
    },
    "hosted_byok": {"enabled": True, "single_process": True},
}


def _claims(**changes):
    return {
        "is_logged_in": True,
        "email": OWNER,
        "email_verified": True,
        "iss": "https://accounts.google.com",
        "sub": "subject-1",
        "exp": time.time() + 3600,
    } | changes


@pytest.mark.parametrize(
    "secrets",
    [
        {},
        {"hosted_byok": SECRETS["hosted_byok"]},
        {
            "auth": SECRETS["auth"],
            "hosted_byok": {"enabled": "true", "single_process": True},
        },
        {"auth": SECRETS["auth"], "hosted_byok": {"enabled": True}},
        {"auth": {}, "hosted_byok": {"enabled": True, "single_process": True}},
        {
            "auth": SECRETS["auth"],
            "hosted_byok": {"enabled": True, "single_process": False},
        },
    ],
)
def test_deployment_stays_disabled_without_complete_owner_configuration(secrets):
    assert not cockpit_byok.deployment_enabled(secrets)


@pytest.mark.parametrize(
    "changes",
    [
        {"is_logged_in": False},
        {"email_verified": False},
        {"email_verified": "true"},
        {"sub": ""},
        {"iss": None},
        {"iss": "https://issuer.invalid"},
        {"exp": 0},
        {"exp": None},
    ],
)
def test_unverified_or_expired_identity_is_refused(changes):
    assert cockpit_byok.deployment_enabled(SECRETS)
    assert cockpit_byok.authorized_subject(_claims(), time.time())
    assert cockpit_byok.authorized_subject(_claims(**changes), time.time()) is None


def test_signed_in_identity_quota_is_shared_across_sessions(monkeypatch):
    monkeypatch.setattr(threading.Thread, "start", lambda self: None)
    runtime = HostedWorkstationRuntime()
    with trusted_hosted_context(runtime):
        for _ in range(5):
            session = runtime.open_session("issuer|one")
            assert _submit(session) is None
            runtime._slot.release(session._attempt.slot_owner)
        assert _submit(runtime.open_session("issuer|one")) == "quota"
        assert _submit(runtime.open_session("issuer|two")) is None


def test_quota_storage_bound_and_expiration(monkeypatch):
    monkeypatch.setattr(cockpit_byok, "MAX_TRACKED_IDENTITIES", 2)
    clock = [1000.0]
    monkeypatch.setattr(cockpit_byok.time, "monotonic", lambda: clock[0])
    runtime = HostedWorkstationRuntime()
    assert runtime.charge("one") and runtime.charge("two")
    assert not runtime.charge("three")
    clock[0] += 3600
    assert runtime.charge("three")
    assert list(runtime._starts) == ["three"]


def test_process_wide_hourly_ceiling_bounds_all_identities(monkeypatch):
    monkeypatch.setattr(cockpit_byok, "MAX_RUNS_PER_PROCESS_PER_HOUR", 3)
    clock = [1000.0]
    monkeypatch.setattr(cockpit_byok.time, "monotonic", lambda: clock[0])
    runtime = HostedWorkstationRuntime()
    assert all(runtime.charge(name) for name in ("a", "b", "c"))
    assert not runtime.charge("d")
    assert len(runtime._starts) == 3  # A refused start is not recorded.
    clock[0] += 3600
    assert runtime.charge("d")


def test_slot_expiration_does_not_let_stale_owner_release_new_run(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(cockpit_byok.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(cockpit_byok.time, "time", lambda: clock[0])
    slot = cockpit_byok._LeasedSlot()
    old = slot.acquire()
    assert old is not None and slot.acquire() is None
    clock[0] += cockpit_byok.SLOT_LEASE_SECONDS
    new = slot.acquire()
    assert new is not None and new != old
    slot.release(old)
    assert slot.acquire() is None
    slot.release(new)
    assert slot.acquire() is not None


def test_slot_admission_is_atomic_across_threads():
    slot = cockpit_byok._LeasedSlot()
    barrier = threading.Barrier(12)
    owners = []

    def acquire():
        barrier.wait()
        owners.append(slot.acquire())

    threads = [threading.Thread(target=acquire) for _ in range(12)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
        assert not thread.is_alive()
    assert sum(owner is not None for owner in owners) == 1


def test_stale_attempt_does_not_start_work_or_release_new_owner(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(cockpit_byok.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(cockpit_byok.time, "time", lambda: clock[0])
    runtime = HostedWorkstationRuntime()
    session = runtime.open_session()
    attempt = cockpit_byok._Attempt()
    attempt.slot_owner = runtime._slot.acquire()
    clock[0] += cockpit_byok.SLOT_LEASE_SECONDS
    new_owner = runtime._slot.acquire()
    credential = RunCredential(KEY)
    monkeypatch.setattr(
        cockpit_byok, "_execute", lambda *args: pytest.fail("stale run started")
    )
    session._run(attempt, TASK, None, credential)
    assert attempt.result.category.value == "timed_out"
    assert runtime._slot.active(new_owner)


def _system_env():
    keys = ("SYSTEMROOT", "WINDIR")
    return {key: os.environ[key] for key in keys if key in os.environ}


def _deadline(seconds):
    """Absolute wall-clock deadline argument handed to a worker."""
    return repr(time.time() + seconds)


@pytest.mark.parametrize("close_supervisor", [False, True])
def test_real_watchdog_terminates_blocked_worker(close_supervisor):
    code = (
        "import time; from multi_agent_orchestration._live_gateway_worker "
        "import _start_watchdog; w=_start_watchdog(); "
        "print('ready', flush=True); time.sleep(30)"
    )
    env = {
        **_system_env(),
    }
    process = subprocess.Popen(
        [sys.executable, "-c", code, _deadline(8)], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
    )
    try:
        assert process.stdout.readline().strip() == b"ready"
        ready_at = time.monotonic()
        if close_supervisor:
            process.stdin.close()
        assert process.wait(timeout=12) != 0
        if not close_supervisor:
            assert time.monotonic() - ready_at >= 0.5
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)


def test_lease_expires_on_wall_clock_even_if_monotonic_clock_is_paused(monkeypatch):
    mono, wall = [1000.0], [5000.0]
    monkeypatch.setattr(cockpit_byok.time, "monotonic", lambda: mono[0])
    monkeypatch.setattr(cockpit_byok.time, "time", lambda: wall[0])
    slot = cockpit_byok._LeasedSlot()
    old = slot.acquire()
    wall[0] += cockpit_byok.SLOT_LEASE_SECONDS  # host suspend: monotonic unchanged
    assert not slot.active(old)
    new = slot.acquire()
    assert new is not None and new != old
    slot.release(old)
    assert slot.active(new)


@pytest.mark.parametrize("seconds", [-5, 0, 304, 10_000])
def test_worker_refuses_to_start_without_a_valid_bounded_deadline(seconds):
    code = (
        "from multi_agent_orchestration._live_gateway_worker "
        "import _start_watchdog; _start_watchdog(); print('started', flush=True)"
    )
    process = subprocess.run(
        [sys.executable, "-c", code, _deadline(seconds)],
        stdin=subprocess.PIPE, capture_output=True, env=_system_env(), timeout=30,
    )
    assert process.returncode != 0 and b"started" not in process.stdout


def test_watchdog_exits_when_worker_is_gone_without_waiting_for_deadline():
    target = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1.5)"])
    wall = float(_deadline(120))
    deadline = time.monotonic() + 120
    env = _system_env()
    watchdog = subprocess.Popen(
        [
            sys._base_executable, "-I", "-c",
            live_gateway_worker._WATCHDOG, repr(deadline), repr(wall),
            str(target.pid),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env=env,
    )
    try:
        assert watchdog.stdout.read(1) == b"R"
        started = time.monotonic()
        assert watchdog.wait(timeout=15) is not None
        assert time.monotonic() - started < 14  # not held to the 120 s deadline
        assert target.wait(timeout=5) == 0  # an exited target is never signalled
    finally:
        for process in (watchdog, target):
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)


@pytest.mark.parametrize("expired_clock", ["monotonic", "wall"])
def test_watchdog_either_deadline_clock_terminates_worker(expired_clock):
    target = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    deadline = time.monotonic() + (1 if expired_clock == "monotonic" else 120)
    wall = time.time() + (1 if expired_clock == "wall" else 120)
    watchdog = subprocess.Popen(
        [
            sys._base_executable, "-I", "-c",
            live_gateway_worker._WATCHDOG, repr(deadline), repr(wall),
            str(target.pid),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env=_system_env(),
    )
    try:
        assert watchdog.stdout.read(1) == b"R"
        assert watchdog.wait(timeout=8) == 0
        assert target.wait(timeout=5) != 0
    finally:
        for process in (watchdog, target):
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)


def test_worker_fails_closed_when_watchdog_dies():
    code = (
        "import time; from multi_agent_orchestration._live_gateway_worker "
        "import _start_watchdog; w,_=_start_watchdog(); "
        "print('ready', flush=True); w.kill(); time.sleep(30)"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code, _deadline(120)], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=_system_env(),
    )
    try:
        assert process.stdout.readline().strip() == b"ready"
        assert process.wait(timeout=8) == 124
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)


@pytest.mark.parametrize("close_supervisor", [False, True])
def test_watchdog_terminates_actual_blocked_offline_gateway(tmp_path, close_supervisor):
    log = tmp_path / "blocked_roles.txt"
    bootstrap = (
        "import runpy,site,sys;site.addsitedir(sys.argv.pop(1));"
        "path,log=sys.argv[1:3];del sys.argv[1:3];"
        "runpy.run_path(path)['_mock_worker'](log,'stall')"
    )
    env = {
        **_system_env(),
        "PYTHON_DOTENV_DISABLED": "1",
        "OTEL_SDK_DISABLED": "true",
        "LANGSMITH_TRACING": "false",
        "LANGCHAIN_TRACING_V2": "false",
        "DO_NOT_TRACK": "1",
    }
    process = subprocess.Popen(
        [
            sys._base_executable, "-I", "-c", bootstrap,
            sysconfig.get_path("purelib"), str(Path(__file__).resolve()), str(log),
            "multi_agent_orchestration.hosted_gateway", "hosted_gateway",
            str(MODULE / "src/multi_agent_orchestration/hosted_gateway.py"),
            _deadline(18),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env=env,
    )
    try:
        process.stdin.write(json.dumps(KEY).encode() + b"\n")
        process.stdin.flush()
        assert json.loads(process.stdout.readline()) == {"ready": True}
        request = ModelRequest(
            selection=_selection(), role=GraphRole.RESEARCHER,
            prompt="ROLE=RESEARCHER. Assess the task.", max_output_tokens=100,
            max_reply_bytes=1000, timeout_ms=30000,
        )
        process.stdin.write(request.model_dump_json().encode() + b"\n")
        process.stdin.flush()
        _wait(lambda: log.exists(), seconds=8)
        assert process.poll() is None
        if close_supervisor:
            process.stdin.close()
        assert process.wait(timeout=23) != 0
        assert log.read_text().splitlines() == ["RESEARCHER"]
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)


def test_same_google_subject_is_stable_across_issuer_and_email():
    a = cockpit_byok.authorized_subject(_claims(), time.time())
    b = cockpit_byok.authorized_subject(
        _claims(iss="accounts.google.com", email="another@example.test"), time.time()
    )
    assert a == b == "google|subject-1"


@pytest.mark.parametrize(
    ("claims", "enabled"),
    [
        (_claims(), True),
        (_claims(email="intruder@example.test"), True),
        ({"is_logged_in": False}, False),
    ],
)
def test_stock_page_offers_key_entry_only_to_authorized_sign_in(
    monkeypatch, claims, enabled
):
    st.cache_resource.clear()
    monkeypatch.setattr(st, "secrets", SECRETS)
    monkeypatch.setattr(st, "user", SimpleNamespace(to_dict=lambda: claims))
    at = AppTest.from_file(str(MODULE / "app.py"), default_timeout=30).run()
    assert not at.exception
    assert bool(at.text_input) is enabled
    assert at.button(key="local_live_run").disabled  # Ollama stays unavailable.
    labels = [button.label for button in at.button]
    assert ("Authorize and run once" in labels) is enabled
    assert ("Sign in to use hosted BYOK" in labels) is (not claims["is_logged_in"])


def test_authorized_deployed_run_and_revocation(monkeypatch, offline_worker):
    log, processes = offline_worker("stall")
    st.cache_resource.clear()
    claims = _claims()
    monkeypatch.setattr(st, "secrets", SECRETS)
    monkeypatch.setattr(st, "user", SimpleNamespace(to_dict=lambda: claims))
    at = AppTest.from_file(str(MODULE / "app.py"), default_timeout=30).run()
    tab = next(tab for tab in at.tabs if tab.label == "Live BYOK")
    tab.selectbox[1].select(MODEL)
    tab.text_input[0].set_value(KEY)
    tab.checkbox[0].check()
    next(b for b in tab.button if b.label == "Authorize and run once").click().run()
    assert not at.exception
    session = at.session_state.hosted_session
    _wait(log.exists)
    claims["exp"] = 0  # Expired or revoked identity cancels its own active run.
    at.run()
    assert not at.exception and not at.text_input
    assert "hosted_session" not in at.session_state
    assert _wait(lambda: session.status[1]).outcome.value == "cancelled"
    assert processes[0].returncode is not None
