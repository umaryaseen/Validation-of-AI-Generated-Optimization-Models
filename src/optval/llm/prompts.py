"""Deterministic prompt construction for the candidate-generation protocol."""

from __future__ import annotations

import hashlib

from optval.families import f1_cflp, f2_clsp

PROMPT_VERSION = "v2"
SUPPORTED_PROMPT_VERSIONS = ("v1", "v2")
PROMPT_VERSIONS = SUPPORTED_PROMPT_VERSIONS


def build_prompt(spec_id: str, prompt_version: str = PROMPT_VERSION) -> str:
    """Return the deterministic prompt for a registered F1/F2 specification."""
    if prompt_version not in SUPPORTED_PROMPT_VERSIONS:
        raise ValueError(f"Unsupported prompt version {prompt_version!r}")
    if spec_id in f1_cflp.SPEC_TEXTS:
        module = f1_cflp
    elif spec_id in f2_clsp.SPEC_TEXTS:
        module = f2_clsp
    else:
        raise ValueError(f"Unknown specification {spec_id!r}")

    if module is f1_cflp:
        applicable_keys = ["I", "J", "d", "u", "f", "c"]
        if spec_id == "F1-a":
            applicable_keys.append("P")
        elif spec_id == "F1-b":
            applicable_keys.extend(("K", "m"))
        decision_indices = {
            "open": "open[j], j in J",
            "ship": "ship[i,j], (i, j) in I x J",
            "assign": "assign[i,j], (i, j) in I x J",
        }
        decision_names = f1_cflp.DECISION_NAMES_BY_SPEC[spec_id]
    else:
        applicable_keys = ["P", "T", "d", "h", "s", "a", "C", "I0"]
        if spec_id == "F2-a":
            applicable_keys.append("L")
        elif spec_id == "F2-b":
            applicable_keys.append("Q")
        elif spec_id == "F2-c":
            applicable_keys.append("S")
        decision_indices = {"prod": "prod[p,t], (p, t) in P x T", "inv": "inv[p,t], (p, t) in P x T",
                            "setup": "setup[p,t], (p, t) in P x T"}
        decision_names = f2_clsp.DECISION_NAMES
    schema_lines = "\n".join(f'{key}: {module.DATA_SCHEMA[key]}' for key in applicable_keys)
    decision_contract = "\n".join(
        f"- {decision_indices[name]}: mapping to a Pyomo expression"
        for name in decision_names
    )
    if prompt_version == "v1":
        return _build_prompt_v1(module, spec_id, schema_lines, decision_contract)
    if module is f1_cflp:
        value_name, value_expr = (("assign", "model.z[i, j]") if spec_id == "F1-c" else
                                  ("ship", "model.x[i, j]"))
        example = ('    return {"open": {j: model.y[j] for j in model.J},\n'
                   f'            "{value_name}": {{(i, j): {value_expr} for i in model.I for j in model.J}}\n'
                   '    }')
    else:
        example = ('    return {"prod": {(p, t): model.q[p, t] for p in model.P for t in model.T},\n'
                   '            "inv": {(p, t): model.inv[p, t] for p in model.P for t in model.T},\n'
                   '            "setup": {(p, t): model.z[p, t] for p in model.P for t in model.T}}')
    return (
        f"Problem description:\n{module.SPEC_TEXTS[spec_id]}\n"
        f"Data dictionary schema and key names:\n{schema_lines}\n\n"
        "Required Python/Pyomo contract:\n"
        "Implement build_model(data) returning a Pyomo ConcreteModel. Implement decision_expressions(model) "
        "returning a dict with exactly these expected decision keys. Each value must be a nested dict keyed by "
        "the exact index or index tuple. For example:\n"
        "def decision_expressions(model):\n"
        f"{example}\n\n"
        "Output a single self-contained Python module. Do not perform external I/O or call a solver inside build_model."
    )


def _build_prompt_v1(module, spec_id: str, schema_lines: str, decision_contract: str) -> str:
    """Preserved original v1 bytes for historical replay and cache verification."""
    return (
        f"Problem description:\n{module.SPEC_TEXTS[spec_id]}\n"
        f"Data dictionary schema and key names:\n{schema_lines}\n\n"
        "Required Python/Pyomo contract:\n"
        "Implement build_model(data) returning a Pyomo ConcreteModel. Implement "
        "decision_expressions(model) returning a dict with exactly these expected decision keys, each mapped as follows:\n"
        f"{decision_contract}\n\n"
        "Output a single self-contained Python module. Do not perform external I/O or call a solver inside build_model."
    )


def prompt_hash(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()
