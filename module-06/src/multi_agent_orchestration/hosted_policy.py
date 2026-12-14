"""Application-owned hosted inference targets and credential input bounds."""

from __future__ import annotations

import re
from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .live_contracts import LiveBudget

HOSTED_MODELS = MappingProxyType({"gemini": ("gemini-3.5-flash-lite",)})
MAX_KEY_CHARS = 512
MAX_TASK_CHARS = 1_500
# Deployed (signed-in) admission only; process memory, so a restart resets it.
MAX_RUNS_PER_IDENTITY_PER_HOUR = 5
# Per-process aggregate ceiling on admitted starts; bounds worker churn on the host.
MAX_RUNS_PER_PROCESS_PER_HOUR = 60


def hosted_budget() -> LiveBudget:
    """Return fixed policy data. This does not grant execution authority."""
    from .live_contracts import LiveBudget

    return LiveBudget(
        max_model_calls=3,
        max_repair_attempts=0,
        max_concurrency=1,
        deadline_ms=75_000,
        call_timeout_ms=20_000,
        max_input_chars=MAX_TASK_CHARS,
        max_output_tokens=1_500,
        max_reply_bytes=12_000,
    )


def allowed_hosted_target(provider: str, model: str) -> bool:
    return (
        type(provider) is str
        and type(model) is str
        and model in HOSTED_MODELS.get(provider, ())
    )


def valid_api_key(value: object) -> bool:
    # Syntax alone cannot verify ownership, plan, project, or provider acceptance.
    # Google authorization keys (the AI Studio default) contain a period.
    return (
        type(value) is str
        and 20 <= len(value) <= MAX_KEY_CHARS
        and re.fullmatch(r"[A-Za-z0-9_.-]+", value) is not None
    )
