"""Shared fixtures. Paths come from the repo root, so tests run from any working directory."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("OPTVAL_ROOT", str(ROOT))

from optval.config import Config, load_config  # noqa: E402
from optval.experiment import load_benchmark, make_harness, make_pools  # noqa: E402
from optval.families.f1_cflp import FAMILY  # noqa: E402
from optval.solver import ReferenceCache, solver_version  # noqa: E402
from optval.types import Instance  # noqa: E402
from optval.validators.core import Harness  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"


@pytest.fixture(scope="session")
def cfg() -> Config:
    return load_config(ROOT / "configs" / "f1_base.yaml")


@pytest.fixture(scope="session")
def pools(cfg: Config) -> dict[str, list[Instance]]:
    return make_pools(cfg)


@pytest.fixture(scope="session")
def bench(cfg: Config):
    return load_benchmark(cfg.mutants_file)


@pytest.fixture(scope="session")
def harness(cfg: Config):
    """In-process harness (trusted benchmark code) with an in-memory reference cache shared by all tests."""
    cache = ReferenceCache(cfg.solver.fingerprint(solver_version()), path=None)
    h: Harness = make_harness(cfg, FAMILY, cache, sandbox=False)
    yield h
    h.close()


G2_CONFIG = str(ROOT / "configs" / "f1_f2_mutants.yaml")
F1_SPECS = ("F1-base", "F1-a", "F1-b", "F1-c")
F2_SPECS = ("F2-base", "F2-a", "F2-b", "F2-c")
ALL_SPECS = F1_SPECS + F2_SPECS
