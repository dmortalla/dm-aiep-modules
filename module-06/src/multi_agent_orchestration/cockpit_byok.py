"""Hosted BYOK identity, submission, admission, and result boundary."""

from __future__ import annotations

import asyncio
import threading
import time
from collections import deque
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from .hosted_policy import (
    MAX_RUNS_PER_IDENTITY_PER_HOUR,
    MAX_RUNS_PER_PROCESS_PER_HOUR,
    MAX_TASK_CHARS,
    allowed_hosted_target,
    hosted_budget,
    valid_api_key,
)
from .live_errors import LiveFailureCategory
from .observability_contracts import Outcome

if TYPE_CHECKING:
    from .canonical_contracts import LiveWorkflowEvent
    from .hosted_gateway import RunCredential
    from .live_contracts import LiveAuthorization, LiveWorkflowResult
    from .live_observation import LiveTerminalObservation

FORM_LIFETIME_SECONDS = 900
MAX_TRACKED_IDENTITIES = 10000
GOOGLE_ISSUERS = frozenset(("https://accounts.google.com", "accounts.google.com"))
SLOT_LEASE_SECONDS = 80.0
_RUNTIME = ContextVar("module6_hosted_workstation", default=None)


@dataclass(frozen=True)
class HostedResult:
    """Only finalized observation and validated, untrusted model text."""

    outcome: Outcome
    category: LiveFailureCategory | None = None
    terminal: LiveTerminalObservation | None = None
    events: tuple[LiveWorkflowEvent, ...] = ()
    result: LiveWorkflowResult | None = field(default=None, repr=False)
    langsmith: str = "unavailable"
    otel: str = "unavailable"
    metrics: str = "unavailable"


@dataclass(frozen=True, eq=False)
class HostedForm:
    id: UUID = field(default_factory=uuid4)
    created: float = field(default_factory=time.monotonic, repr=False)


class _Attempt:
    def __init__(self):
        self.workflow_id, self.task_id = uuid4(), uuid4()
        self.cancel = threading.Event()
        self.result: HostedResult | None = None
        self.slot_owner: UUID | None = None


class _LeasedSlot:
    """Process-local lease; stale owners cannot release a newer admission."""

    def __init__(self):
        self._lock = threading.Lock()
        self._owner: UUID | None = None
        self._deadline = 0.0
        self._wall_deadline = 0.0

    def _live(self) -> bool:
        # Both clocks must be inside the lease: a suspend pauses the monotonic
        # clock on some hosts, and a wall-clock step must not extend a lease.
        return time.monotonic() < self._deadline and time.time() < self._wall_deadline

    def acquire(self) -> UUID | None:
        with self._lock:
            if self._owner is not None and self._live():
                return None
            self._owner = uuid4()
            self._deadline = time.monotonic() + SLOT_LEASE_SECONDS
            self._wall_deadline = time.time() + SLOT_LEASE_SECONDS
            return self._owner

    def release(self, owner: UUID) -> None:
        with self._lock:
            if self._owner == owner:
                self._owner = None

    def active(self, owner: UUID | None) -> bool:
        with self._lock:
            return (
                owner is not None
                and self._owner == owner
                and self._live()
            )


class HostedWorkstationRuntime:
    """Process-wide admission with no retained sessions, credentials or results."""

    def __init__(self):
        self._slot = _LeasedSlot()
        self._quota_lock = threading.Lock()
        self._starts: dict[str, deque[float]] = {}
        self._process_starts: deque[float] = deque()

    def open_session(self, subject: str | None = None) -> HostedSession:
        return HostedSession(self, subject)

    def charge(self, subject: str) -> bool:
        """Count one admitted start against a signed-in identity's hourly bound."""
        now = time.monotonic()
        with self._quota_lock:
            while self._process_starts and now - self._process_starts[0] >= 3600:
                self._process_starts.popleft()
            if len(self._process_starts) >= MAX_RUNS_PER_PROCESS_PER_HOUR:
                return False
            for key in tuple(self._starts):
                if now - self._starts[key][-1] >= 3600:
                    del self._starts[key]
            if (
                subject not in self._starts
                and len(self._starts) >= MAX_TRACKED_IDENTITIES
            ):
                return False
            starts = self._starts.setdefault(subject, deque())
            while starts and now - starts[0] >= 3600:
                starts.popleft()
            if len(starts) >= MAX_RUNS_PER_IDENTITY_PER_HOUR:
                return False
            starts.append(now)
            self._process_starts.append(now)
            return True


def deployment_enabled(secrets: object) -> bool:
    """Require explicit server configuration and a single-process deployment."""
    try:
        section = secrets["hosted_byok"]
        auth = secrets["auth"]
        return (
            section["enabled"] is True
            and section["single_process"] is True
            and all(
                isinstance(auth[key], str) and auth[key]
                for key in (
                    "client_id",
                    "client_secret",
                    "cookie_secret",
                    "redirect_uri",
                )
            )
            and auth["server_metadata_url"]
            == "https://accounts.google.com/.well-known/openid-configuration"
        )
    except Exception:
        return False


def authorized_subject(claims: Mapping[str, object], now: float) -> str | None:
    """Bind a verified Google OIDC login to its stable subject."""
    issuer, subject, expires = (claims.get(name) for name in ("iss", "sub", "exp"))
    if (
        claims.get("is_logged_in") is not True
        or claims.get("email_verified") is not True
        or type(issuer) is not str
        or issuer not in GOOGLE_ISSUERS
        or type(subject) is not str
        or not 1 <= len(subject) <= 255
        or type(expires) not in (int, float)
        or not now < expires
    ):
        return None
    return f"google|{subject}"


@contextmanager
def trusted_hosted_context(runtime: HostedWorkstationRuntime) -> Iterator[None]:
    token = _RUNTIME.set(runtime)
    try:
        yield
    finally:
        _RUNTIME.reset(token)


def current_hosted_runtime() -> HostedWorkstationRuntime | None:
    runtime = _RUNTIME.get()
    return runtime if type(runtime) is HostedWorkstationRuntime else None


class HostedSession:
    """Per-session callback state. Only an admitted context can start a run."""

    def __init__(self, runtime: HostedWorkstationRuntime, subject: str | None = None):
        self._runtime = runtime
        self._subject = subject  # None only for the single-user workstation.
        self._lock = threading.Lock()
        self._form = HostedForm()
        self._attempt: _Attempt | None = None

    def belongs_to(
        self, runtime: HostedWorkstationRuntime, subject: str | None = None
    ) -> bool:
        return self._runtime is runtime and self._subject == subject

    @property
    def form(self) -> HostedForm:
        with self._lock:
            return self._form

    def reset_form(self) -> None:
        with self._lock:
            self._form = HostedForm()

    @property
    def status(self) -> tuple[bool, HostedResult | None]:
        with self._lock:
            if self._attempt is None:
                return False, None
            if self._attempt.result is None and not self._runtime._slot.active(
                self._attempt.slot_owner
            ):
                self._attempt.cancel.set()
                self._attempt.result = HostedResult(
                    Outcome.FAILED, LiveFailureCategory.TIMED_OUT
                )
            result = self._attempt.result
            return result is None, result

    def cancel(self) -> None:
        with self._lock:
            if self._attempt is not None and self._attempt.result is None:
                self._attempt.cancel.set()

    def submit(
        self,
        form: HostedForm,
        *,
        confirmed: bool,
        provider: str,
        model: str,
        api_key: str,
        instruction: str,
    ) -> str | None:
        """Consume the server form and authorize at most one bounded attempt."""
        if current_hosted_runtime() is not self._runtime:
            return "unavailable"
        with self._lock:
            if form is not self._form:
                return "stale_form"
            self._form = HostedForm()
            if time.monotonic() - form.created >= FORM_LIFETIME_SECONDS:
                return "stale_form"
            if confirmed is not True or not allowed_hosted_target(provider, model):
                return "authorization_refused"
            if not valid_api_key(api_key):
                return "invalid_key"
            if (
                type(instruction) is not str
                or len(instruction) > MAX_TASK_CHARS
                or not instruction.strip()
                or api_key in instruction
            ):
                return "invalid_task"
            if self._attempt is not None and self._attempt.result is None:
                if self._runtime._slot.active(self._attempt.slot_owner):
                    return "busy"
                self._attempt.cancel.set()
            slot_owner = self._runtime._slot.acquire()
            if slot_owner is None:
                return "busy"
            if self._subject is not None and not self._runtime.charge(self._subject):
                self._runtime._slot.release(slot_owner)
                return "quota"
            credential = None
            try:
                from .hosted_gateway import RunCredential
                from .live_contracts import ExecutionClass, LiveAuthorization

                credential = RunCredential(api_key)
                authorization = LiveAuthorization(
                    mode="live-model",
                    selection={
                        "execution_class": ExecutionClass.HOSTED_MODEL_INFERENCE,
                        "provider": provider,
                        "model": model,
                    },
                    budget=hosted_budget(),
                )
                attempt = _Attempt()
                attempt.slot_owner = slot_owner
                self._attempt = attempt
                threading.Thread(
                    target=self._run,
                    args=(attempt, instruction, authorization, credential),
                    daemon=True,
                    name="module6-hosted-run",
                ).start()
            except Exception:
                if credential is not None:
                    credential.clear()
                self._attempt = None
                self._runtime._slot.release(slot_owner)
                return "runtime_failure"
        return None

    def _run(
        self,
        attempt: _Attempt,
        instruction: str,
        authorization: LiveAuthorization,
        credential: RunCredential,
    ) -> None:
        result = HostedResult(
            Outcome.FAILED, LiveFailureCategory.UNEXPECTED_PROVIDER_FAILURE
        )
        try:
            if self._runtime._slot.active(attempt.slot_owner):
                result = asyncio.run(
                    _execute(attempt, instruction, authorization, credential)
                )
            else:
                result = HostedResult(Outcome.FAILED, LiveFailureCategory.TIMED_OUT)
        except (Exception, asyncio.CancelledError):
            pass  # No exception, task, or secret survives into presentation state.
        finally:
            credential.clear()
            with self._lock:
                if attempt.result is None:
                    attempt.result = result
                self._runtime._slot.release(attempt.slot_owner)


async def _execute(
    attempt: _Attempt,
    instruction: str,
    authorization: LiveAuthorization,
    credential: RunCredential,
) -> HostedResult:
    from .canonical_contracts import EvidenceSource
    from .canonical_workflow import CanonicalWorkflowError, execute_canonical_workflow
    from .cockpit_local_live import _project_metrics, _project_otel, _project_smith
    from .observability import Observability

    if attempt.cancel.is_set():
        return HostedResult(Outcome.CANCELLED)
    observer = Observability()
    task = asyncio.create_task(
        execute_canonical_workflow(
            instruction,
            authorization=authorization,
            credential=credential,
            workflow_id=attempt.workflow_id,
            task_id=attempt.task_id,
            observer=observer,
        )
    )
    try:
        while not task.done():
            if attempt.cancel.is_set():
                task.cancel()
                break
            await asyncio.wait((task,), timeout=0.05)
        receipt = await task
    except (CanonicalWorkflowError, asyncio.CancelledError):
        receipt = None
    (terminal,) = observer.live_terminal_records
    if (
        terminal.evidence_source != EvidenceSource.HOSTED_PROVIDER_EXECUTION
        or terminal.workflow_id != attempt.workflow_id
        or terminal.task_id != attempt.task_id
        or (
            receipt is not None
            and (
                receipt.result.evidence.trace_id != terminal.trace_id
                or receipt.result.evidence.selection != authorization.selection
                or receipt.result.evidence.budget != authorization.budget
            )
        )
    ):
        return HostedResult(
            Outcome.FAILED, LiveFailureCategory.UNEXPECTED_PROVIDER_FAILURE
        )
    projections = {}
    for name, project in (
        ("langsmith", lambda: _project_smith(terminal)),
        ("otel", lambda: _project_otel(observer, terminal)),
        ("metrics", lambda: _project_metrics(observer, terminal)),
    ):
        try:
            projections[name] = project()
        except Exception:
            projections[name] = "unavailable"
    return HostedResult(
        terminal.outcome,
        terminal.category,
        terminal,
        observer.live_records,
        None if receipt is None else receipt.result,
        **projections,
    )
