"""Fixture: a candidate whose build never finishes in time (sandbox must kill it)."""
import time

from optval.families.f1_cflp import build_model as _build, decision_expressions  # noqa: F401


def build_model(data):
    time.sleep(60)
    return _build(data)
