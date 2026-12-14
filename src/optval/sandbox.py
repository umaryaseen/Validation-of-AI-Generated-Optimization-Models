"""Unix worker for candidate execution. Source checks and process guards apply before candidate code runs.

Generated candidates are self-contained Python files. Importable benchmark references are trusted registry entries.
The worker uses a separate, bounded JSON channel so neither candidate output nor Python pickles enter the parent.
These are process-level safeguards for generated model code. Python policies alone cannot isolate hostile native code.
"""

from __future__ import annotations

import ast
import json
import os
import resource
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path
from types import CodeType
from typing import Any, Callable

_MODEL_IMPORTS = {
    "__future__", "abc", "collections", "dataclasses", "decimal", "enum", "fractions", "functools", "itertools",
    "math", "numpy", "operator", "pathlib", "pyomo", "random", "statistics", "time", "typing",
}
_DYNAMIC_CODE = {"breakpoint", "compile", "eval", "exec", "__import__"}
_FILE_CALLS = {
    "open", "write", "writelines", "write_text", "write_bytes", "save", "savez", "savez_compressed", "savetxt",
    "dump", "tofile", "to_csv", "to_excel", "unlink", "touch", "mkdir", "rmdir",
}
_DENIED_EVENTS = {
    "subprocess.Popen", "os.system", "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.spawn",
    "os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.link", "os.symlink", "os.chmod", "os.chown",
    "os.truncate", "os.utime",
}
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
_HEADER = struct.Struct("!I")
_MAX_MESSAGE = 16 * 1024 * 1024


def compile_candidate(path: Path) -> CodeType:
    """Check and compile the same bytes, bypassing cached candidate bytecode."""
    tree = ast.parse(path.read_bytes(), filename=str(path))
    for node in ast.walk(tree):
        forbidden: str | None = None
        if isinstance(node, ast.Import):
            forbidden = next((f"import {a.name}" for a in node.names if a.name.split(".")[0] not in _MODEL_IMPORTS),
                             None)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level or module.split(".")[0] not in _MODEL_IMPORTS:
                forbidden = f"import from {'.' * node.level}{module}"
            else:
                forbidden = next((f"import {a.name}" for a in node.names if a.name in _DYNAMIC_CODE | _FILE_CALLS),
                                 None)
        elif isinstance(node, ast.Call):
            fn = node.func
            name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else None
            if name in _FILE_CALLS or name in {"system", "popen"}:
                forbidden = f"call to {name}"
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in _DYNAMIC_CODE:
            forbidden = f"use of {node.id}"
        elif isinstance(node, ast.Attribute) and node.attr in _DYNAMIC_CODE:
            forbidden = f"use of {node.attr}"
        if forbidden:
            raise PermissionError(f"source check rejected {forbidden} on line {node.lineno}")
    return compile(tree, str(path), "exec")


def worker_environment() -> dict[str, str]:
    """Environment passed at process creation. Pin native numerical libraries to one thread."""
    return {
        "PATH": os.defpath,
        "LC_ALL": "C",
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "VECLIB_MAXIMUM_THREADS": "1",
    }


def apply_memory_limits(memory_limit_mb: float) -> list[str]:
    """Cap data and address space independently. Some macOS releases reject a finite RLIMIT_AS."""
    limit = int(memory_limit_mb * 1024**2)
    warnings: list[str] = []
    platform = "macOS" if sys.platform == "darwin" else sys.platform
    for name in ("RLIMIT_DATA", "RLIMIT_AS"):
        kind = getattr(resource, name, None)
        if kind is None:
            warnings.append(f"{platform} does not expose {name}")
            continue
        try:
            soft, hard = resource.getrlimit(kind)
            cap = min([limit, *(n for n in (soft, hard) if n != resource.RLIM_INFINITY)])
            resource.setrlimit(kind, (cap, cap))
        except (OSError, ValueError) as exc:
            warnings.append(f"{platform} rejected {name} ({exc}); continuing with available memory limits")
    return warnings


def worker_rss_bytes(pid: int) -> int | None:
    """Sample resident memory from outside the worker (fallback when setrlimit is unavailable)."""
    try:
        result = subprocess.run(["/bin/ps", "-o", "rss=", "-p", str(pid)], env=worker_environment(),
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=0.25, check=True)
        return int(result.stdout.strip()) * 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def lock_network() -> None:
    def denied(*args: Any, **kwargs: Any) -> Any:
        raise PermissionError("network access is disabled in the candidate worker")

    for name in ("socket", "SocketType", "socketpair", "create_connection", "create_server",
                 "getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr", "getnameinfo"):
        if hasattr(socket, name):
            setattr(socket, name, denied)


def _audit(event: str, args: tuple[Any, ...]) -> None:
    if event.startswith("socket."):
        raise PermissionError("network access is disabled in the candidate worker")
    if event in _DENIED_EVENTS:
        raise PermissionError(f"{event} is disabled in the candidate worker")
    # Pyomo wraps already-open pipe descriptors during solver output capture.
    if event == "open" and not isinstance(args[0], int) and args[2] & _WRITE_FLAGS:
        raise PermissionError("file writes are disabled in the candidate worker")


def _timeout(channel: socket.socket, deadline: float | None, interval: float | None = None) -> None:
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("sandbox deadline expired")
        channel.settimeout(min(remaining, interval) if interval else remaining)


def send_message(channel: socket.socket, message: dict, deadline: float | None = None) -> None:
    payload = json.dumps(message, separators=(",", ":")).encode()
    if len(payload) > _MAX_MESSAGE:
        raise ValueError("sandbox message exceeds size limit")
    _timeout(channel, deadline)
    channel.sendall(_HEADER.pack(len(payload)) + payload)


def read_message(channel: socket.socket, deadline: float | None = None,
                 watchdog: Callable[[], None] | None = None) -> dict:
    def read_exact(size: int) -> bytes:
        received = bytearray()
        while len(received) < size:
            if watchdog is not None:
                watchdog()
            _timeout(channel, deadline, interval=0.5 if watchdog is not None else None)
            try:
                part = channel.recv(size - len(received))
            except TimeoutError:
                if watchdog is None or deadline is None or time.monotonic() >= deadline:
                    raise
                continue
            if not part:
                raise EOFError("candidate worker closed the channel")
            received.extend(part)
        return received

    size, = _HEADER.unpack(read_exact(_HEADER.size))
    if size > _MAX_MESSAGE:
        raise ValueError("sandbox message exceeds size limit")
    message = json.loads(read_exact(size))
    if not isinstance(message, dict):
        raise ValueError("sandbox response must be an object")
    return message


def _on_wire(result: dict) -> dict:
    """Send decision values in index order since JSON map keys cannot be tuples."""
    if result["values"] is not None:
        result["values"] = {name: [result["values"][name][idx] for idx in indices]
                            for name, indices in result["indices"].items()}
    return result


def decode_result(result: dict) -> dict:
    indices = result["indices"]
    if indices is not None:
        indices = {name: [tuple(i) if isinstance(i, list) else i for i in ids] for name, ids in indices.items()}
        result["indices"] = indices
        if result["values"] is not None:
            result["values"] = {name: dict(zip(ids, result["values"][name], strict=True))
                                for name, ids in indices.items()}
    return result


def _work(channel: socket.socket) -> None:
    from optval.config import SandboxConfig
    from optval.interface import _contract_fail, execute_candidate, load_candidate
    from optval.probe_exec import execute_probe
    from optval.types import SolverSettings

    cfg = read_message(channel)
    settings = SolverSettings(**cfg["settings"])
    sandbox = SandboxConfig(**cfg["sandbox"])
    warnings = apply_memory_limits(sandbox.memory_limit_mb)
    lock_network()
    sys.addaudithook(_audit)
    try:
        candidate = load_candidate(cfg["ref"], precheck_source=True)
    except BaseException as exc:
        send_message(channel, {"error": f"load failed: {type(exc).__name__}: {exc}"[:1000], "warnings": warnings})
        return
    send_message(channel, {"error": None, "warnings": warnings})

    while True:
        request = read_message(channel)
        op = request["op"]
        if op == "close":
            return
        try:
            if op == "probe":
                result = execute_probe(candidate, request["data"], request["request"], settings,
                                       sandbox.build_timeout_s)
            else:
                result = execute_candidate(candidate, request["data"], settings, sandbox.build_timeout_s,
                                           read_decisions=op == "solve", relax=op == "lp")
                result = _on_wire(result)
        except BaseException as exc:
            detail = f"worker error: {type(exc).__name__}: {exc}"[:1000]
            result = ({"error": detail, "solver_calls": 0, "wall_time_s": 0.0} if op == "probe"
                      else _contract_fail(detail, settings))
        send_message(channel, result)


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as worker_channel:
        try:
            _work(worker_channel)
        except (EOFError, BrokenPipeError, ConnectionResetError):
            pass
