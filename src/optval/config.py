"""Load the versioned YAML configuration (D-005, "Reproducibility and caching")."""

from __future__ import annotations

import hashlib
import math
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
    probe_max_solves: float = 60.0  # hard deadline of one probe request = build + this many solver time limits + grace
    memory_limit_mb: float = 2048.0  # MiB, applied to each worker before loading a candidate

    def __post_init__(self) -> None:
        if not math.isfinite(self.memory_limit_mb) or self.memory_limit_mb <= 0:
            raise ValueError("sandbox.memory_limit_mb must be finite and positive")


@dataclass(frozen=True)
class ProbeConfig:
    """Probes X, S, W (D-005): run on eval instances of the V2 (R) and V3 (targeted) suites up to ``max_budget``."""

    enabled: bool = False
    max_budget: int = 10  # D-005 budget: S and W run at budgets up to 10 instances
    witnesses: int = 5  # W: random objective vectors per instance
    separation_tol: float = 1e-5  # S: scaled violation (a.e - b) / max(1, |b|, max|a|) above this is a flag
    box_factor: float = 10.0  # S: box |e_k| <= box_factor * max(1, valid bound of decision k)
    max_retries: int = 2  # S: re-solves after an unconfirmed stage-1 selector optimum
    only_on_value_pass: bool = True  # skip probes where the value comparison already flags the instance; the combined
    # columns (V2+X, V2+XSW, ...) and the miss attribution are unchanged by this, probe-only columns then count
    # flags on value-passing instances (the increment over value comparison, D-005 H2c)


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
    generator_module: str = "optval.generators.f1_gen"
    probes: ProbeConfig = ProbeConfig()


def project_root() -> Path:
    return Path(os.environ.get("OPTVAL_ROOT", os.getcwd())).resolve()


def load_config(path: str | Path) -> Config:
    path = Path(path)
    root = project_root()
    if not path.is_absolute():
        path = root / path
    raw_bytes = path.read_bytes()
    raw = yaml.safe_load(raw_bytes)

    solver = _solver_settings(raw["solver"])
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
    gen_module = raw.get("generator_module", "optval.generators.f1_gen")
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
        generator_module=gen_module,
    )


# ---------------------------------------------------------------------------------------------------------------------
# Multi-specification configuration (Sprint 2: all 8 MUST specifications in one run)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class MultiConfig:
    path: Path
    root: Path
    config_hash: str
    specs: dict[str, Config]  # spec_id -> per-specification config (shared solver, tolerances, probes, output)
    jobs: int
    sandbox: bool
    reference_cpu_limit_s: float  # check on the worst reference CPU time in the parallel precompute (step 2)
    output_dir: Path
    runs_file: Path
    reference_cache_file: Path
    summary_md: Path
    summary_json: Path
    families: dict[str, list[str]]  # family id -> spec ids
    ground_truth_summary: Path | None = None


def is_multi_config(path: str | Path) -> bool:
    path = Path(path)
    if not path.is_absolute():
        path = project_root() / path
    return "specs" in (yaml.safe_load(path.read_bytes()) or {})


def _solver_settings(s: dict[str, Any]) -> SolverSettings:
    if s.get("name", "highs") != "highs":
        raise ValueError("Only HiGHS is supported (D-003 item 5).")
    return SolverSettings(
        time_limit_s=float(s["time_limit_s"]),
        mip_rel_gap=float(s["mip_rel_gap"]),
        mip_abs_gap=float(s.get("mip_abs_gap", 1e-9)),
        primal_feasibility_tolerance=float(s["primal_feasibility_tolerance"]),
        mip_feasibility_tolerance=float(s["mip_feasibility_tolerance"]),
        threads=int(s["threads"]),
        random_seed=int(s["random_seed"]),
        polish_integers=bool(s.get("polish_integers", False)),
    )


def load_multi_config(path: str | Path) -> MultiConfig:
    """One YAML for all specifications: shared solver/tolerances/sandbox/probes/pools/eval/output blocks, one entry per
    family (modules, generator sizes, mutants file) and one entry per specification (targeted profiles)."""
    path = Path(path)
    root = project_root()
    if not path.is_absolute():
        path = root / path
    raw_bytes = path.read_bytes()
    raw = yaml.safe_load(raw_bytes)
    chash = hashlib.sha256(raw_bytes).hexdigest()[:16]
    solver = _solver_settings(raw["solver"])
    tolerances = Tolerances(**{k: float(v) for k, v in raw["tolerances"].items()})
    sandbox = SandboxConfig(**{k: float(v) for k, v in raw.get("sandbox", {}).items()})
    pr = raw.get("probes", {})
    probes = ProbeConfig(
        enabled=bool(pr.get("enabled", True)),
        max_budget=int(pr.get("max_budget", 10)),
        witnesses=int(pr.get("witnesses", 5)),
        separation_tol=float(pr.get("separation_tol", 1e-5)),
        box_factor=float(pr.get("box_factor", 10.0)),
        max_retries=int(pr.get("max_retries", 2)),
        only_on_value_pass=bool(pr.get("only_on_value_pass", True)),
    )
    ev = raw["eval"]
    out = raw["output"]
    output_dir = root / out["dir"]
    ex = raw.get("execution", {})
    jobs = int(ex.get("jobs", 0)) or (os.cpu_count() or 1)

    reference_cache_file = output_dir / out.get("reference_cache", "reference_cache.json")
    specs: dict[str, Config] = {}
    fam_specs: dict[str, list[str]] = {}
    for entry in raw["specs"]:
        sid = entry["spec_id"]
        fam = raw["families"][entry["family"]]
        fam_specs.setdefault(entry["family"], []).append(sid)
        eval_cfg = EvalConfig(
            replicates=int(ev["replicates"]),
            budgets=tuple(sorted(int(b) for b in ev["budgets"])),
            targeted_profiles=tuple(entry["targeted_profiles"]),
            nominal_profile=str(ev.get("nominal_profile", "nominal")),
        )
        profiles = ["R", *eval_cfg.targeted_profiles, eval_cfg.nominal_profile]
        pools: dict[str, PoolConfig] = {}
        for name, p in raw["pools"].items():
            if name == "eval":
                per = {"R": eval_cfg.replicates * eval_cfg.max_budget}
                per.update({prof: eval_cfg.replicates * eval_cfg.per_targeted_profile for prof in eval_cfg.targeted_profiles})
                per[eval_cfg.nominal_profile] = eval_cfg.replicates
            else:
                default = int(p["per_profile_default"])
                over = {k: int(v) for k, v in p.get("per_profile", {}).items()}
                per = {prof: over.get(prof, default) for prof in profiles}
            pools[name] = PoolConfig(name=name, seed_base=int(p["seed_base"]), per_profile=per)
        specs[sid] = Config(
            path=path, root=root, config_hash=chash, spec_id=sid, family_module=fam["family_module"],
            solver=solver, tolerances=tolerances, sandbox=sandbox, generator=dict(fam["generator"]), pools=pools,
            eval=eval_cfg, mutants_file=root / fam["mutants_file"], output_dir=output_dir,
            runs_file=output_dir / out["runs_file"], reference_cache_file=reference_cache_file,
            summary_md=output_dir / out.get("summary_md", "summary.md"),
            summary_json=output_dir / out.get("summary_json", "summary.json"),
            generator_module=fam["generator_module"], probes=probes,
        )
    return MultiConfig(
        path=path, root=root, config_hash=chash, specs=specs, jobs=jobs, sandbox=bool(ex.get("sandbox", True)),
        reference_cpu_limit_s=float(ex.get("reference_cpu_limit_s", 1.0)),
        output_dir=output_dir, runs_file=output_dir / out["runs_file"],
        reference_cache_file=reference_cache_file,
        summary_md=output_dir / out.get("summary_md", "summary.md"),
        summary_json=output_dir / out.get("summary_json", "summary.json"), families=fam_specs,
        ground_truth_summary=root / raw["ground_truth_summary"] if "ground_truth_summary" in raw else None,
    )


def load_spec_config(path: str | Path, spec_id: str | None = None) -> Config:
    """Per-specification config from either a single-spec YAML (G1) or a multi-spec YAML (Sprint 2)."""
    if is_multi_config(path):
        mc = load_multi_config(path)
        if spec_id is None:
            raise ValueError("multi-spec config: spec_id required")
        return mc.specs[spec_id]
    cfg = load_config(path)
    if spec_id is not None and spec_id != cfg.spec_id:
        raise ValueError(f"config is for {cfg.spec_id}, not {spec_id}")
    return cfg
