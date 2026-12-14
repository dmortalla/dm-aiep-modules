"""Private local process entry point; fail closed on any attempted external access."""

import contextlib
import io
import ipaddress
import json
import os
import socket
import sys
import traceback
from pathlib import Path

from .contracts import RuntimeId, WorkflowRequest
from .errors import InvalidWorkflowRequestError


def _use_isolated_windows_storage() -> None:
    """Resolve CrewAI's explicit storage root before appdirs looks up a user profile."""
    if sys.platform != "win32":
        return
    import appdirs

    directory = os.environ.get("CREWAI_STORAGE_DIR")
    if not directory or Path(directory).resolve() != Path.cwd().resolve():
        return
    original = appdirs.user_data_dir

    def user_data_dir(appname=None, appauthor=None, version=None, roaming=False):
        # CrewAI 0.193.2 passes the absolute run directory as its app name.
        # appdirs still calls SHGetFolderPath before joining that absolute path.
        if appname == directory and appauthor == "CrewAI" and version is None:
            return directory
        return original(appname, appauthor, version, roaming)

    appdirs.user_data_dir = user_data_dir


def main() -> None:
    """Execute one fixed offline crew and return a bounded private JSON envelope."""
    attempts = []
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_dns = socket.getaddrinfo

    def local(host):
        if host in ("localhost", b"localhost"):
            return True
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            return False

    def connect(sock, address):
        if isinstance(address, tuple) and local(address[0]):
            return original_connect(sock, address)
        attempts.append(True)
        raise RuntimeError("Offline CrewAI denies external connections.")

    def connect_ex(sock, address):
        if isinstance(address, tuple) and local(address[0]):
            return original_connect_ex(sock, address)
        attempts.append(True)
        raise RuntimeError("Offline CrewAI denies external connections.")

    def dns(host, *args, **kwargs):
        if local(host):
            return original_dns(host, *args, **kwargs)
        attempts.append(True)
        raise RuntimeError("Offline CrewAI denies external DNS.")

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
    socket.getaddrinfo = dns
    try:
        request = WorkflowRequest.model_validate_json(sys.stdin.buffer.read(32_000))
        if request.runtime != RuntimeId.CREWAI:
            raise InvalidWorkflowRequestError("Crew worker requires explicit CrewAI.")
        with contextlib.redirect_stdout(io.StringIO()):
            _use_isolated_windows_storage()
            from ._crewai_adapter import run_crew

            result = run_crew(request)
        if attempts:
            raise RuntimeError("CrewAI attempted forbidden external access.")
        packet = {"output": result.model_dump(mode="json")}
    except Exception as exc:
        packet = {
            "error_type": type(exc).__name__,
            "cause": traceback.format_exc()[-4096:],
        }
    print(json.dumps(packet), flush=True)


if __name__ == "__main__":
    main()
    if sys.platform == "win32":
        # This pipe-only child has finished its protocol. Third-party shutdown
        # hooks can touch unavailable native console handles after the flush.
        # The parent still reaps the child and owns temporary-directory cleanup.
        os._exit(0)
