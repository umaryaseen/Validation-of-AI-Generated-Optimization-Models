"""Load the versioned YAML configuration (D-005, "Reproducibility and caching")."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from optval.types import SolverSettings, Tolerances


@dataclass(frozen=True)
class PoolConfig:
    name: str
    seed_base: int
    per_profile: dict[str, int]


@dataclass(frozen=True)
class SandboxConfig:
    build_timeout_s: float = 5.0
    grace_s: float = 2.0
    startup_timeout_s: float = 60.0


@dataclass(frozen=True)
class EvalConfig:
    replicates: int
    budgets: tuple[int, ...]
    targeted_profiles: tuple[str, ...]
    nominal_profile: str = "nominal"  # V1's benchmark-like profile; one instance per replicate

    @property
    def max_budget(self) -> int:
        return max(self.budgets)

    @property
    def per_targeted_profile(self) -> int:
        """Instances per targeted profile needed by one replicate's round-robin suite of size max_budget."""
        k = len(self.targeted_profiles)
        return -(-self.max_budget // k)


@dataclass(frozen=True)
class Config:
    path: Path
    root: Path
    config_hash: str
    spec_id: str
    family_module: str
    solver: SolverSettings
    tolerances: Tolerances
    sandbox: SandboxConfig
    generator: dict[str, Any]
    pools: dict[str, PoolConfig]
    eval: EvalConfig
    mutants_file: Path
    output_dir: Path
    runs_file: Path
    reference_cache_file: Path
    summary_md: Path
    summary_json: Path


def project_root() -> Path:
    return Path(os.environ.get("OPTVAL_ROOT", os.getcwd())).resolve()


def load_config(path: str | Path) -> Config:
    path = Path(path)
    root = project_root()
    if not path.is_absolute():
        path = root / path
    raw_bytes = path.read_bytes()
    raw = yaml.safe_load(raw_bytes)

    s = raw["solver"]
    if s.get("name", "highs") != "highs":
        raise ValueError("Only HiGHS is supported in Sprint 1 (D-003 item 5).")
    solver = SolverSettings(
        time_limit_s=float(s["time_limit_s"]),
        mip_rel_gap=float(s["mip_rel_gap"]),
        mip_abs_gap=float(s.get("mip_abs_gap", 1e-9)),
        primal_feasibility_tolerance=float(s["primal_feasibility_tolerance"]),
        mip_feasibility_tolerance=float(s["mip_feasibility_tolerance"]),
        threads=int(s["threads"]),
        random_seed=int(s["random_seed"]),
    )
    tolerances = Tolerances(**{k: float(v) for k, v in raw["tolerances"].items()})
    sandbox = SandboxConfig(**{k: float(v) for k, v in raw.get("sandbox", {}).items()})

    ev = raw["eval"]
    eval_cfg = EvalConfig(
        replicates=int(ev["replicates"]),
        budgets=tuple(sorted(int(b) for b in ev["budgets"])),
        targeted_profiles=tuple(ev["targeted_profiles"]),
        nominal_profile=str(ev.get("nominal_profile", "nominal")),
    )

    pools: dict[str, PoolConfig] = {}
    for name, p in raw["pools"].items():
        if name == "eval":
            per = {"R": eval_cfg.replicates * eval_cfg.max_budget}
            per.update({prof: eval_cfg.replicates * eval_cfg.per_targeted_profile for prof in eval_cfg.targeted_profiles})
            per[eval_cfg.nominal_profile] = eval_cfg.replicates
        else:
            per = {k: int(v) for k, v in p["per_profile"].items()}
        pools[name] = PoolConfig(name=name, seed_base=int(p["seed_base"]), per_profile=per)

    out = raw["output"]
    output_dir = root / out["dir"]
    return Config(
        path=path,
        root=root,
        config_hash=hashlib.sha256(raw_bytes).hexdigest()[:16],
        spec_id=raw["spec_id"],
        family_module=raw["family_module"],
        solver=solver,
        tolerances=tolerances,
        sandbox=sandbox,
        generator=raw["generator"],
        pools=pools,
        eval=eval_cfg,
        mutants_file=root / raw["benchmark"]["mutants_file"],
        output_dir=output_dir,
        runs_file=output_dir / out["runs_file"],
        reference_cache_file=output_dir / out["reference_cache"],
        summary_md=output_dir / out.get("summary_md", "summary.md"),
        summary_json=output_dir / out.get("summary_json", "summary.json"),
    )
