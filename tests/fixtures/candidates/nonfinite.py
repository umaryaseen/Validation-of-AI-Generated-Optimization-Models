"""Fixture: a decision expression evaluates to a non-finite value."""
from optval.families.f1_cflp import build_model  # noqa: F401


def decision_expressions(model):
    return {
        "open": {j: model.y[j] * float("inf") for j in model.J},
        "ship": {(i, j): model.x[i, j] for i in model.I for j in model.J},
    }
