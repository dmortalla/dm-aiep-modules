"""Inject hosted capability only for hardened workstation Streamlit sessions."""

import runpy
from pathlib import Path

import streamlit as st
from multi_agent_orchestration.cockpit_byok import (
    HostedWorkstationRuntime,
    trusted_hosted_context,
)


@st.cache_resource
def process_admission() -> HostedWorkstationRuntime:
    return HostedWorkstationRuntime()


APP = Path(__file__).with_name("app.py")
port = st.get_option("server.port")
address = f"127.0.0.1:{port}"
if (
    st.get_option("server.address") == "127.0.0.1"
    and st.get_option("server.enableCORS") is True
    and st.get_option("server.enableXsrfProtection") is True
    and st.get_option("client.showErrorDetails") == "none"
    and st.context.headers.get("Host") == address
    and st.context.headers.get("Origin") == f"http://{address}"
):
    with trusted_hosted_context(process_admission()):
        runpy.run_path(str(APP), run_name="__main__")
else:
    runpy.run_path(str(APP), run_name="__main__")
