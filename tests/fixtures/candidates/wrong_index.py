"""Fixture: correct model, but decision expressions indexed by position instead of the specified ids."""
from optval.families.f1_cflp import build_model  # noqa: F401


def decision_expressions(model):
    J = list(model.J)
    I = list(model.I)
    return {
        "open": {k: model.y[j] for k, j in enumerate(J)},
        "ship": {(i, j): model.x[i, j] for i in I for j in J},
    }
