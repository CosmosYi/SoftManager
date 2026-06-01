from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
PORT_GUARD = REPO_ROOT / "scripts" / "dev" / "port_guard.sh"


def _require_posix_port_tools() -> None:
    if os.name == "nt":
        pytest.skip("port_guard.sh relies on POSIX lsof/kill behavior")


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_until_listening(port: int, timeout: float = 5.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.05)
    raise AssertionError(f"port {port} did not start listening in time")


def _start_http_server(port: int) -> subprocess.Popen[str]:
    process_kwargs = {}
    if os.name == "nt":
        process_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        process_kwargs["preexec_fn"] = os.setsid

    process = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
        **process_kwargs,
    )
    _wait_until_listening(port)
    return process


def _stop_process(process: subprocess.Popen[str]) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        process.terminate()
    else:
        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    process.wait(timeout=5)


def test_port_guard_kills_matching_process() -> None:
    _require_posix_port_tools()
    port = _free_port()
    server = _start_http_server(port)
    try:
        result = subprocess.run(
            ["bash", "./scripts/dev/port_guard.sh", str(port)],
            capture_output=True,
            text=True,
            check=False,
            cwd=REPO_ROOT,
        )

        assert result.returncode == 0
        server.wait(timeout=5)
    finally:
        _stop_process(server)


def test_port_guard_kills_unexpected_process_too() -> None:
    _require_posix_port_tools()
    port = _free_port()
    server = _start_http_server(port)
    try:
        result = subprocess.run(
            ["bash", "./scripts/dev/port_guard.sh", str(port)],
            capture_output=True,
            text=True,
            check=False,
            cwd=REPO_ROOT,
        )

        assert result.returncode == 0
        server.wait(timeout=5)
    finally:
        _stop_process(server)
