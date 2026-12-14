"""Static source policy, runtime guards and deadline recovery for generated candidates."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from optval import sandbox
from optval.config import SandboxConfig
from optval.interface import SandboxExecutor
from optval.types import Outcome, SolverSettings

_VALID_CANDIDATE = """\
import pyomo.environ as pyo

def build_model(data):
    if data.get("hang"):
        while True:
            pass
    m = pyo.ConcreteModel()
    m.x = pyo.Var(bounds=(0, 1))
    m.obj = pyo.Objective(expr=m.x)
    return m

def decision_expressions(model):
    return {"quantity": {("a", "b"): model.x}}
"""


def _file(tmp_path: Path, source: str) -> str:
    path = tmp_path / "candidate.py"
    path.write_text(source)
    return str(path)


@pytest.mark.parametrize("module", ["subprocess", "socket", "urllib.request", "requests", "http.client", "ftplib",
                                    "shutil", "ctypes", "os"])
def test_forbidden_imports_are_prechecked(tmp_path, module):
    suffix = "from urllib import request" if module == "urllib.request" else f"import {module} as forbidden"
    path = _file(tmp_path, suffix + "\n" + _VALID_CANDIDATE)
    with pytest.raises(PermissionError, match="source check rejected import"):
        sandbox.compile_candidate(Path(path))


@pytest.mark.parametrize("statement", [
    "eval('1')", "exec('pass')", "open('generated.txt', 'w')",
    "from pathlib import Path\nPath('generated.txt').write_text('x')",
    "import os\nos.system('true')", "import os\nos.popen('true')",
])
def test_forbidden_calls_are_prechecked(tmp_path, statement):
    with pytest.raises(PermissionError, match="source check rejected"):
        sandbox.compile_candidate(Path(_file(tmp_path, statement + "\n" + _VALID_CANDIDATE)))


@pytest.mark.parametrize("statement", ["import subprocess", "import socket\nsocket.socket()", "open('out', 'w')"])
def test_rejected_source_is_a_worker_contract_failure(tmp_path, statement):
    with SandboxExecutor(_file(tmp_path, statement + "\n" + _VALID_CANDIDATE), SolverSettings(), SandboxConfig()) as ex:
        rec = ex.run({})["record"]
    assert rec["status"] == Outcome.CONTRACT_FAIL.value
    assert "source check rejected" in rec["detail"]


def test_runtime_blocks_socket_creation_and_file_writes_in_clean_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("OPTVAL_TEST_SECRET", "must-not-be-passed")
    file_path = tmp_path / "forbidden.txt"
    code = """
import os
import socket
import sys
import json
from optval.sandbox import _audit, lock_network

lock_network()
sys.addaudithook(_audit)
output = {}
for name, action in (
    ("socket", socket.socket),
    ("connect", lambda: socket.create_connection(("localhost", 1))),
    ("file", lambda: open(sys.argv[1], "w")),
):
    try:
        action()
    except PermissionError as exc:
        output[name] = str(exc)
output["secret"] = os.environ.get("OPTVAL_TEST_SECRET")
print(json.dumps(output))
"""
    result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(file_path)], env=sandbox.worker_environment(),
                            check=True, capture_output=True, text=True, timeout=10)
    assert json.loads(result.stdout) == {
        "socket": "network access is disabled in the candidate worker",
        "connect": "network access is disabled in the candidate worker",
        "file": "file writes are disabled in the candidate worker",
        "secret": None,
    }
    assert not file_path.exists()


def test_mac_memory_limit_rejection_preserves_other_limit(monkeypatch):
    attempted = []

    def set_limit(kind, limits):
        attempted.append((kind, limits))
        if kind == sandbox.resource.RLIMIT_AS:
            raise OSError("address space limit unavailable")

    monkeypatch.setattr(sandbox.sys, "platform", "darwin")
    monkeypatch.setattr(sandbox.resource, "getrlimit", lambda _: (sandbox.resource.RLIM_INFINITY,) * 2)
    monkeypatch.setattr(sandbox.resource, "setrlimit", set_limit)
    warnings = sandbox.apply_memory_limits(256)
    assert attempted == [(kind, (256 * 1024**2,) * 2) for kind in
                         (sandbox.resource.RLIMIT_DATA, sandbox.resource.RLIMIT_AS)]
    assert len(warnings) == 1
    assert "macOS rejected RLIMIT_AS" in warnings[0]


def test_rss_watchdog_reports_contract_fail(monkeypatch, tmp_path):
    from optval import interface

    monkeypatch.setattr(interface, "worker_rss_bytes", lambda _: 10 * 1024**3)
    path = _file(tmp_path, _VALID_CANDIDATE)
    with SandboxExecutor(path, SolverSettings(), SandboxConfig()) as ex:
        ex._watch_rss = True
        rec = ex.run({})["record"]
    assert rec["status"] == Outcome.CONTRACT_FAIL.value
    assert "resident memory" in rec["detail"]


def test_infinite_loop_is_killed_and_worker_recovers(tmp_path):
    settings = replace(SolverSettings(), time_limit_s=0.25)
    config = SandboxConfig(build_timeout_s=0.5, grace_s=0.5)
    with SandboxExecutor(_file(tmp_path, _VALID_CANDIDATE), settings, config) as ex:
        result = ex.run({"hang": True})["record"]
        assert result["status"] in (Outcome.CONTRACT_FAIL.value, Outcome.TIMEOUT.value)
        assert "sandbox limit" in result["detail"]
        assert ex.restarts == 1
        recovered = ex.run({})
        assert recovered["record"]["status"] == Outcome.OPTIMAL.value
        assert recovered["values"] == {"quantity": {("a", "b"): 0.0}}
