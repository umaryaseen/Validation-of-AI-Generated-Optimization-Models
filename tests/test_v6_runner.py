"""Batch recovery and raw replay without a provider connection."""

import json
from types import SimpleNamespace

import pytest

from experiments import run_v6_critic as runner
from optval.llm.critic_reporting import TOKEN_FIELDS


class APIObject(dict):
    def model_dump(self, *, mode):
        assert mode == "json"
        return dict(self)


@pytest.fixture
def batch_setup(tmp_path, monkeypatch):
    rates = dict(zip(TOKEN_FIELDS, [2.0, 10.0, 2.5, 0.1], strict=True))
    config = runner.Config(tmp_path, tmp_path, "smoke", "config-hash", 20, 60, rates, 0.5)
    ids = [f"example_vote_{n}" for n in range(5)]
    manifest = {
        "protocol": runner.PROTOCOL, "scope": config.scope, "model": runner.MODEL, "request_hash": "request-hash",
        "config_hash": config.config_hash, "price_usd_per_million": rates, "batch_price_multiplier": 0.5,
        "models": [{"candidate_id": "F1-base/input", "spec_id": "F1-base", "cohort": "mutant",
                    "label": "B1", "vote_ids": ids}],
    }
    requests = [{"custom_id": custom_id, "params": {"model": runner.MODEL}} for custom_id in ids]
    monkeypatch.setattr(runner, "prepare", lambda config: (manifest, requests))
    return config, ids, requests


def _result(custom_id, class_id):
    body = json.dumps({"verdict": "faulty", "primary_class": class_id, "rationale": "A requirement is absent."})
    return APIObject(custom_id=custom_id, result={"type": "succeeded", "message": {
        "content": [{"type": "text", "text": body}], "stop_reason": "end_turn", "model": runner.MODEL,
        "usage": {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": 30},
    }})


def _ended(batch_id, succeeded=5):
    assert batch_id == "batch-01"
    return APIObject(processing_status="ended", request_counts={"succeeded": succeeded, "expired": 5 - succeeded},
                     created_at="2026-12-15T12:00:00Z", ended_at="2026-12-15T12:00:03Z")


def test_batch_submit_and_replay_are_idempotent(batch_setup, monkeypatch):
    config, ids, requests = batch_setup
    creates = []

    def create(**payload):
        creates.append(payload["requests"])
        return SimpleNamespace(id="batch-01", processing_status="in_progress")

    def results(batch_id):
        assert batch_id == "batch-01"
        return [_result(ids[n], "B1" if n < 3 else "B2") for n in reversed(range(5))]

    client = SimpleNamespace(messages=SimpleNamespace(
        batches=SimpleNamespace(create=create, retrieve=_ended, results=results)))
    assert runner.submit(config, client=client) == runner.submit(config, client=client) == "batch-01"
    assert creates == [requests]
    assert runner.poll(config, client=client)
    original = runner.replay(config)
    json_before = (config.directory / "summary.json").read_bytes()

    def must_not_call(*args, **kwargs):
        pytest.fail("A processed batch must replay offline")

    monkeypatch.setattr(runner, "_client", must_not_call)
    assert runner.poll(config)
    assert runner.replay(config) == original
    assert (config.directory / "summary.json").read_bytes() == json_before
    assert original["models"][0]["primary_class"] == "B1"
    assert original["accounting"]["total_cost_usd"] == pytest.approx((10 + 100 + 1.5) * 5 / 1e6)
    assert original["accounting"]["batch_cache_hit_requests"] == 5
    assert original["accounting"]["batch_latency_s"] == 3.0


def test_ambiguous_submission_and_missing_slots(batch_setup):
    config, ids, _ = batch_setup

    def lost_connection(**payload):
        raise ConnectionError("provider outcome unknown to client")

    def results(batch_id):
        return [_result(ids[0], "B1"), _result(ids[2], "B2"),
                APIObject(custom_id=ids[1], result={"type": "expired"})]

    client = SimpleNamespace(messages=SimpleNamespace(batches=SimpleNamespace(
        create=lost_connection, retrieve=lambda batch_id: _ended(batch_id, 2), results=results)))
    with pytest.raises(ConnectionError):
        runner.submit(config, client=client)
    with pytest.raises(ValueError, match="unknown outcome"):
        runner.submit(config, client=client)
    assert runner.poll(config, batch_id="batch-01", client=client)
    report = runner.replay(config)
    model = report["models"][0]
    assert model["verdict"] == "unresolved" and model["flagged"] is None
    assert [vote["status"] for vote in model["votes"]] == ["valid", "expired", "valid", "missing", "missing"]
    assert report["mutant_detection"]["B1"]["total"] == 1
    assert report["mutant_detection"]["B1"]["n"] == 0
    assert not report["accounting"]["cost_complete"]
