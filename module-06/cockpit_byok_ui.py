"""Streamlit controls and plain-text display for the hosted workflow."""

import json
import time

import streamlit as st
from multi_agent_orchestration.cockpit_byok import (
    HostedResult,
    HostedSession,
    HostedWorkstationRuntime,
    authorized_subject,
    current_hosted_runtime,
    deployment_enabled,
    trusted_hosted_context,
)
from multi_agent_orchestration.hosted_policy import (
    HOSTED_MODELS,
    MAX_KEY_CHARS,
    MAX_RUNS_PER_IDENTITY_PER_HOUR,
    hosted_budget,
)
from multi_agent_orchestration.live_errors import failure_text
from multi_agent_orchestration.observability_contracts import Outcome

_REFUSALS = {
    "unavailable": "Hosted execution is unavailable in this cockpit.",
    "stale_form": "This form expired or was already submitted. Use the new form.",
    "authorization_refused": "Choose an allowlisted model and confirm one run.",
    "invalid_key": "Enter a Gemini API key without spaces or quotes.",
    "invalid_task": "Enter a task within the character limit and keep keys out of it.",
    "busy": "A hosted run is already active. Wait or cancel your own run.",
    "quota": "Your hourly allowance or this app's hourly capacity is used up. "
    "Try again later.",
    "runtime_failure": "The hosted worker could not start. No provider call was made.",
}


@st.fragment(run_every=1)
def _show_progress(session: HostedSession) -> None:
    active, _ = session.status
    if not active:
        st.rerun()
    st.info("Hosted workflow in progress.")
    if st.button("Cancel hosted run", key="hosted_cancel"):
        session.cancel()
    st.caption("Google may still process or bill a request already sent.")


def _show_result(view: HostedResult) -> None:
    st.subheader("Current hosted attempt")
    terminal = view.terminal
    if view.outcome == Outcome.COMPLETED:
        st.success("All three model contributions passed application validation.")
    elif view.category is not None:
        st.warning(f"{view.category.value} · {failure_text(view.category)}")
    else:
        st.info(f"Attempt {view.outcome.value}.")
    if terminal is None:
        return
    st.caption(
        f"Current session · {terminal.evidence_source.value} · "
        f"LangGraph sequential · {terminal.duration_ms / 1000:.2f} s"
    )
    st.json(
        {
            "workflow_id": str(terminal.workflow_id),
            "trace_id": str(terminal.trace_id),
            "provider": terminal.selection.provider if terminal.selection else None,
            "model": terminal.selection.model if terminal.selection else None,
            **terminal.facts.model_dump(mode="json"),
            "langsmith_local_projection": view.langsmith,
            "otel_local_projection": view.otel,
            "local_metrics": view.metrics,
            "external_delivery": "not_sent",
            "transitions": [
                {
                    "phase": event.phase,
                    "role": event.role.value if event.role else None,
                    "model_calls": event.model_calls,
                }
                for event in view.events
            ],
        },
        expanded=False,
    )
    if view.result is not None:
        for role, content in (
            ("Researcher", view.result.research),
            ("Analyst", view.result.analysis),
            ("Critic", view.result.critique),
        ):
            with st.expander(role, expanded=True):
                st.text(
                    json.dumps(
                        content.model_dump(mode="json"), ensure_ascii=False, indent=2
                    )
                )


def render_hosted_byok() -> None:
    st.subheader("Hosted Live BYOK")
    st.info(
        "Purpose: run Researcher → Analyst → Critic in LangGraph with hosted Gemini "
        "inference using a key from your own Google project."
    )
    st.caption(
        "Action: choose an allowlisted model, submit your key and authorize one "
        "run. Expected result: validated roles, transitions and usage. Current "
        "provider call and token evidence helps prove actual model execution."
    )
    runtime = current_hosted_runtime()
    if runtime is not None:
        _controls(runtime, None)
    else:
        _signed_in_controls()


@st.cache_resource
def _deployed_admission() -> HostedWorkstationRuntime:
    return HostedWorkstationRuntime()


def _discard_session() -> None:
    session = st.session_state.pop("hosted_session", None)
    if type(session) is HostedSession:
        session.cancel()


def _signed_in_controls() -> None:
    """Deployed path: owner-configured sign-in, otherwise nothing to operate."""
    try:
        enabled = deployment_enabled(st.secrets)
    except Exception:
        enabled = False
    if not enabled:
        st.caption(
            "Hosted execution is disabled in this cockpit. The deployment owner "
            "has not enabled authorized sign-in. On your trusted workstation, "
            "start the separate launcher with "
            "`python module-06/run_hosted_byok.py` from the repository root."
        )
        return
    try:
        claims = st.user.to_dict()
    except Exception:
        claims = {}
    subject = authorized_subject(claims, time.time())
    if subject is None:
        _discard_session()
        if claims.get("is_logged_in") is not True:
            st.caption("Hosted execution is limited to authorized signed-in users.")
            st.button("Sign in to use hosted BYOK", on_click=st.login)
        else:
            st.warning("This sign-in is not authorized or has expired.")
            st.button("Sign out", on_click=st.logout, key="hosted_sign_out")
        return
    st.button("Sign out", on_click=st.logout, key="hosted_sign_out")
    runtime = _deployed_admission()
    with trusted_hosted_context(runtime):
        _controls(runtime, subject)


def _controls(runtime: HostedWorkstationRuntime, subject: str | None) -> None:
    session = st.session_state.get("hosted_session")
    if type(session) is not HostedSession or not session.belongs_to(runtime, subject):
        _discard_session()
        session = runtime.open_session(subject)
        st.session_state.hosted_session = session
    where = (
        "Available on this workstation"
        if subject is None
        else f"Authorized sign-in · up to {MAX_RUNS_PER_IDENTITY_PER_HOUR} runs "
        "per hour"
    )
    st.caption(
        f"{where} · Google bills the project attached to your key according to its "
        "tier and usage. The app does not check that tier. On Google's free tier, "
        "submitted content may be used to improve Google products."
    )
    budget = hosted_budget()
    st.caption(
        f"One run allows {budget.max_model_calls} sequential calls, "
        f"{budget.call_timeout_ms // 1000} seconds per call and "
        f"{budget.deadline_ms // 1000} seconds overall, with no retries. Each "
        f"request asks for at most {budget.max_output_tokens:,} output tokens. "
        "Check your project billing and quota before authorizing."
    )
    st.caption(
        "The result includes duration, call counts, provider-reported tokens "
        "when available, and local trace evidence. "
        "Review the model's claims yourself."
    )
    active, view = session.status
    if active:
        _show_progress(session)
        return
    notice = st.session_state.pop("hosted_notice", None)
    if notice in _REFUSALS:
        st.warning(_REFUSALS[notice])

    form = session.form
    key_name = f"hosted_key_{form.id}"
    if st.button("Clear credential form", key="hosted_clear"):
        if key_name in st.session_state:
            del st.session_state[key_name]
        session.reset_form()
        st.rerun()
    st.caption(
        "The masked key is cleared on submission. Use Clear credential form to "
        "discard an unsubmitted key, or Cancel hosted run to stop an active run."
    )
    with st.form(f"hosted_run_{form.id}", clear_on_submit=True, enter_to_submit=False):
        provider = st.selectbox("Hosted provider", tuple(HOSTED_MODELS))
        model = st.selectbox(
            "Hosted model", HOSTED_MODELS.get(provider, ()), index=None
        )
        instruction = st.text_area(
            "Task",
            "Review a bounded plan for reliable multi-agent orchestration.",
            max_chars=budget.max_input_chars,
            help="Google receives the task and validated hand-offs. Use public text.",
        )
        api_key = st.text_input(
            "Your Gemini API key",
            type="password",
            autocomplete="off",
            max_chars=MAX_KEY_CHARS,
            key=key_name,
        )
        confirmed = st.checkbox("I authorize one hosted run on my Google project")
        submitted = st.form_submit_button("Authorize and run once", type="primary")
    if api_key:
        del st.session_state[key_name]
    if submitted:
        try:
            st.session_state.hosted_notice = session.submit(
                form,
                confirmed=confirmed,
                provider=provider,
                model=model,
                api_key=api_key,
                instruction=instruction,
            )
        finally:
            del api_key
        st.rerun()
    if view is not None:
        _show_result(view)
