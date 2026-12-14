"""Private bounded JSON transport for an application-injected gateway factory."""

import asyncio
import contextlib
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time

from .hosted_policy import MAX_KEY_CHARS
from .live_errors import LiveExecutionError, LiveFailureCategory
from .live_validation import validate_live_data
from .model_gateway import ModelRequest, checked_reply

MAX_REQUEST_PACKET = 60_000
MAX_REPLY_PACKET = 110_000

# Separate interpreter: watchdog can run even when inference holds the GIL.
# It enforces the deadline on both clocks (monotonic and wall) so a host suspend,
# which pauses CLOCK_MONOTONIC on Linux, cannot extend the worker's life.
_WATCHDOG = r'''
import os, sys, time
deadline, wall_deadline = float(sys.argv[1]), float(sys.argv[2])
pid = int(sys.argv[3])
if os.name == "nt":
    import ctypes, msvcrt
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    k.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
    target = k.OpenProcess(1 | 0x100000, False, pid)
    if not target: sys.exit(2)
    handle = msvcrt.get_osfhandle(sys.stdin.fileno())
    def lost():
        available = ctypes.c_ulong()
        return not k.PeekNamedPipe(ctypes.c_void_p(handle), None, 0, None,
                                   ctypes.byref(available), None)
    def gone(): return k.WaitForSingleObject(target, 0) == 0
    def kill(): k.TerminateProcess(ctypes.c_void_p(target), 124)
else:
    import select, signal
    target = os.pidfd_open(pid)
    poll = select.poll()
    poll.register(sys.stdin.fileno(), select.POLLHUP | select.POLLERR)
    poll.register(target, select.POLLIN)
    def lost(): return any(fd == sys.stdin.fileno() for fd, _ in poll.poll(0))
    def gone(): return any(fd == target for fd, _ in poll.poll(0))
    def kill(): signal.pidfd_send_signal(target, signal.SIGKILL)
os.write(1, b"R")
while True:
    try:
        if gone():
            break
        if lost() or time.monotonic() >= deadline or time.time() >= wall_deadline:
            kill(); break
        time.sleep(.1)
    except (OSError, ValueError):
        break
'''


def _start_watchdog() -> tuple[subprocess.Popen, threading.Event]:
    # Last argument is the supervisor's absolute wall-clock deadline. The monotonic
    # deadline is derived here, so the two clocks agree at worker start.
    wall_deadline = float(sys.argv.pop())
    remaining = wall_deadline - time.time()
    if not 0 < remaining <= 303:
        raise ValueError("invalid worker deadline")
    deadline = time.monotonic() + remaining
    watchdog = subprocess.Popen(
        [
            sys._base_executable, "-I", "-c", _WATCHDOG,
            repr(deadline), repr(wall_deadline), str(os.getpid()),
        ],
        stdin=sys.stdin.buffer,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    if watchdog.stdout.read(1) != b"R":
        raise RuntimeError("watchdog unavailable")
    closing = threading.Event()

    def watchdog_guard() -> None:
        watchdog.wait()
        if not closing.is_set():
            os._exit(124)

    threading.Thread(target=watchdog_guard, daemon=True).start()
    return watchdog, closing


def main() -> None:
    """Load trusted application code; never select a provider from model data.

    Factory location arguments come only from the parent's injected callable.
    This worker contains no provider, credential lookup, retry or fallback.
    Exceptions and unsolicited stdout are discarded, never sent to the parent.
    """
    watchdog, closing = _start_watchdog()
    transport = sys.stdout

    def emit(packet: dict) -> None:
        encoded = json.dumps(packet, ensure_ascii=True, separators=(",", ":"))
        if len(encoded) > MAX_REPLY_PACKET:
            encoded = json.dumps({"error": "output_too_large"})
        transport.write(encoded + "\n")
        transport.flush()

    async def serve() -> None:
        module_name, factory_name, source = sys.argv[1:]
        # Load the exact source selected by the trusted injected callable once.
        # No import fallback can substitute a different application factory.
        spec = importlib.util.spec_from_file_location(module_name, source)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        factory = module
        for name in factory_name.split("."):
            factory = getattr(factory, name)
        if (module_name, factory_name) == (
            "multi_agent_orchestration.hosted_gateway", "hosted_gateway"
        ):
            # Bounded bootstrap packet. Only the reviewed hosted factory reads it.
            line = sys.stdin.buffer.readline(MAX_KEY_CHARS + 4)
            if not line.endswith(b"\n"):
                return
            gateway = factory(json.loads(line))
            del line
        else:
            gateway = factory()
        emit({"ready": True})
        while True:
            line = sys.stdin.buffer.readline(MAX_REQUEST_PACKET + 1)
            if not line:
                return
            if len(line) > MAX_REQUEST_PACKET or not line.endswith(b"\n"):
                emit({"error": "unexpected_provider_failure"})
                return
            try:
                request = validate_live_data(ModelRequest, json.loads(line))
                raw = await gateway.complete(request)
                reply = checked_reply(request, raw)
                emit({"reply": reply.model_dump(mode="json")})
            except LiveExecutionError as error:
                # Reconstruct a closed enum; even a constructed exception is data.
                category = LiveFailureCategory(error.category)
                emit({"error": category.value})
            except Exception:
                emit({"error": "unexpected_provider_failure"})

    with open(os.devnull, "w", encoding="utf-8") as sink:
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            try:
                asyncio.run(serve())
            except Exception:
                emit({"error": "unexpected_provider_failure"})
    closing.set()
    if watchdog.stdout is not None:
        watchdog.stdout.close()


if __name__ == "__main__":
    main()
