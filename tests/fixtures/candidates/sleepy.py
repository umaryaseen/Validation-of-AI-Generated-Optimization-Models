"""Fixture: a candidate whose build never finishes in time (sandbox must kill it)."""
import time

def build_model(data):
    time.sleep(60)


def decision_expressions(model):
    return {}
