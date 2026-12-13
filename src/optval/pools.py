"""Instance pools and validator suites (D-003 "Pool separation", D-005 "Metrics").

Three pools are kept strictly apart: ``dev`` (building and debugging), ``oracle`` (ground truth) and ``eval``
(instances validators see in reported runs). Seeds are disjoint by construction (``seed_base`` per pool, an offset of
100 000 per profile); instance hashes are checked as well, so two different seeds that happen to produce the same data
would still be caught.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from typing import Any, Callable, Iterable

from optval.config import PoolConfig
from optval.types import Instance

# Fixed order: a profile's seed offset is its index here, so appending keeps every existing seed. "nominal" (V1 only)
# was appended on 2026-12-13; 9 profiles x 100 000 stays below the 1 000 000 spacing of the pool seed bases.
PROFILE_ORDER: tuple[str, ...] = ("R", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "nominal")
PROFILE_SEED_STRIDE = 100_000


def canonical_json(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)


def instance_hash(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(data).encode()).hexdigest()


def build_pool(spec_id: str, cfg: PoolConfig, generate: Callable[[str, int], dict[str, Any]]) -> list[Instance]:
    out: list[Instance] = []
    for profile, n in cfg.per_profile.items():
        if n >= PROFILE_SEED_STRIDE:
            raise ValueError("per-profile pool size must stay below the seed stride")
        p_idx = PROFILE_ORDER.index(profile)
        for k in range(n):
            seed = cfg.seed_base + p_idx * PROFILE_SEED_STRIDE + k
            data = generate(profile, seed)
            out.append(
                Instance(
                    instance_id=f"{spec_id}/{cfg.name}/{profile}/{k:03d}",
                    spec_id=spec_id,
                    pool=cfg.name,
                    profile=profile,
                    seed=seed,
                    hash=instance_hash(data),
                    data=data,
                )
            )
    return out


def check_disjoint(pools: dict[str, list[Instance]]) -> None:
    """Raise ``AssertionError`` if an instance hash or a seed appears twice within or across pools."""
    seen: dict[str, str] = {}
    seeds: dict[int, str] = {}
    problems: list[str] = []
    for name, insts in pools.items():
        for inst in insts:
            if inst.hash in seen:
                problems.append(f"hash {inst.hash[:12]} in {seen[inst.hash]} and {inst.instance_id}")
            seen[inst.hash] = inst.instance_id
            if inst.seed in seeds:
                problems.append(f"seed {inst.seed} in {seeds[inst.seed]} and {inst.instance_id}")
            seeds[inst.seed] = inst.instance_id
    if problems:
        raise AssertionError("pools are not disjoint: " + "; ".join(problems[:5]))


def by_profile(instances: Iterable[Instance]) -> dict[str, list[Instance]]:
    groups: dict[str, list[Instance]] = defaultdict(list)
    for inst in instances:
        groups[inst.profile].append(inst)
    for v in groups.values():
        v.sort(key=lambda x: x.seed)
    return dict(groups)


def r_suite(eval_pool: list[Instance], replicate: int, size: int) -> list[Instance]:
    """Replicate ``r`` of the random suite: R instances ``[r*size, (r+1)*size)`` of the eval pool (nested in N)."""
    rs = by_profile(eval_pool)["R"]
    suite = rs[replicate * size : (replicate + 1) * size]
    if len(suite) < size:
        raise ValueError("eval pool too small for this replicate")
    return suite


def nominal_instance(eval_pool: list[Instance], replicate: int, profile: str = "nominal") -> Instance:
    """V1's benchmark-like instance for replicate ``r``: the r-th ``nominal`` instance of the eval pool."""
    ns = by_profile(eval_pool).get(profile, [])
    if replicate >= len(ns):
        raise ValueError("eval pool has too few nominal instances for this replicate")
    return ns[replicate]


def rotation(profiles: tuple[str, ...], replicate: int) -> tuple[str, ...]:
    start = replicate % len(profiles)
    return profiles[start:] + profiles[:start]


def targeted_suite(eval_pool: list[Instance], replicate: int, size: int, profiles: tuple[str, ...]) -> list[Instance]:
    """Round-robin over ``profiles`` with the starting profile rotated by replicate (RT-1), so N=1 is not always P1."""
    groups = by_profile(eval_pool)
    k = len(profiles)
    per = -(-size // k)
    order = rotation(profiles, replicate)
    slices = {p: groups[p][replicate * per : (replicate + 1) * per] for p in profiles}
    suite: list[Instance] = []
    for t in range(size):
        p = order[t % k]
        if t // k >= len(slices[p]):
            raise ValueError("eval pool too small for this replicate")
        suite.append(slices[p][t // k])
    return suite
