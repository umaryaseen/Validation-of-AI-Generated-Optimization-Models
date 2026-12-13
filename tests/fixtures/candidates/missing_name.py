"""Fixture: decision 'ship' missing."""
from optval.families.f1_cflp import build_model  # noqa: F401


def decision_expressions(model):
    return {"open": {j: model.y[j] for j in model.J}}
