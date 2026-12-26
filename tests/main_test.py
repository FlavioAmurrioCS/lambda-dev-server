from __future__ import annotations

import http.client
import os
import signal
import socket
import subprocess
import sys
import time
from importlib.metadata import version
from typing import TYPE_CHECKING

import pytest

from lambda_dev_server import __main__ as cli

if TYPE_CHECKING:
    from pathlib import Path

HANDLER = """\
def handler(event, context):
    return {"statusCode": 200, "body": "hola " + event["path"]}
"""


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _get(port: int, path: str) -> tuple[int, str]:
    """Send a request, and retry while the server starts."""
    deadline = time.monotonic() + 30
    while True:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read().decode("utf-8")
        except (OSError, http.client.HTTPException):
            if time.monotonic() > deadline:
                raise
            time.sleep(0.1)
        finally:
            connection.close()


def _start(cwd: Path, port: int, *args: str) -> subprocess.Popen[bytes]:
    command = ["lambda-dev-server", "app.handler", "--port", str(port), *args]
    if sys.platform == "win32":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen(command, cwd=cwd, creationflags=flags)  # noqa: S603
    return subprocess.Popen(command, cwd=cwd)  # noqa: S603


def _stop(process: subprocess.Popen[bytes]) -> None:
    if sys.platform == "win32":
        # Windows can't send Ctrl+C to a single process group.
        process.send_signal(signal.CTRL_BREAK_EVENT)
    else:
        process.send_signal(signal.SIGINT)
    try:
        process.wait(timeout=15)
    finally:
        process.kill()


def test_uvicorn_serves_the_handler(tmp_path: Path) -> None:
    tmp_path.joinpath("app.py").write_text(HANDLER, encoding="utf-8")
    port = _free_port()
    process = _start(tmp_path, port)
    try:
        assert _get(port, "/usuarios") == (200, "hola /usuarios")
        # Nothing but the handler and its bytecode.
        assert {x.name for x in tmp_path.iterdir()} <= {"app.py", "__pycache__"}
    finally:
        _stop(process)


def test_uvicorn_uses_the_workdir(tmp_path: Path) -> None:
    project = tmp_path / "proyecto"
    elsewhere = tmp_path / "otro"
    project.mkdir()
    elsewhere.mkdir()
    app = project / "app.py"
    app.write_text(HANDLER, encoding="utf-8")
    port = _free_port()
    process = _start(elsewhere, port, "--workdir", str(project))
    try:
        assert _get(port, "/") == (200, "hola /")
        if sys.platform == "win32":
            # uvicorn restarts with Ctrl+C there, which _start turns off with its process group.
            return
        deadline = time.monotonic() + 15
        while _get(port, "/") != (200, "buenos días /"):
            assert time.monotonic() < deadline, "the server didn't reload"
            # uvicorn misses a change in its first moments, so save the file until it reloads.
            app.write_text(HANDLER.replace("hola", "buenos días"), encoding="utf-8")
            time.sleep(0.5)
    finally:
        _stop(process)


def test_two_servers_in_one_folder(tmp_path: Path) -> None:
    tmp_path.joinpath("app.py").write_text(HANDLER, encoding="utf-8")
    ports = [_free_port(), _free_port()]
    processes = [_start(tmp_path, port) for port in ports]
    try:
        assert [_get(port, "/") for port in ports] == [(200, "hola /")] * 2
    finally:
        for process in processes:
            _stop(process)


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["--version"])
    assert error.value.code == 0
    assert capsys.readouterr().out.strip().endswith(f" {version('lambda-dev-server')}")


def test_main_falls_back_to_wsgiref(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[tuple[str, str, str, int]] = []

    def run_uvicorn(**_kwargs: object) -> None:
        raise ModuleNotFoundError

    def run_wsgi(*, package: str, module: str, host: str, port: int) -> None:
        calls.append((package, module, host, port))

    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(cli, "run_uvicorn", run_uvicorn)
    monkeypatch.setattr(cli, "run_wsgi", run_wsgi)
    args = ["paquete.app.handler", "--host", "0.0.0.0", "--port", "8080"]  # noqa: S104
    assert cli.main([*args, "--workdir", str(tmp_path)]) == 0
    assert calls == [("paquete.app", "handler", "0.0.0.0", 8080)]  # noqa: S104
    assert sys.path[-1] == os.path.realpath(tmp_path)
