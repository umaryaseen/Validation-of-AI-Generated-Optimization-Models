"""Offline tests for LLM candidate generation and its sandbox execution boundary."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from optval.experiment import precompute_spec, spec_config
from optval.llm.evaluation import evaluate_llm_candidate
from optval.llm.generators import (
    CandidateGenerator,
    GenerationConfig,
    extract_python_source,
    generate_candidate_set,
)
from optval.llm.prompts import PROMPT_VERSION, build_prompt, prompt_hash
from optval.solver import solver_version


class _FakeMessages:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


class _FakeClient:
    def __init__(self, response):
        self.messages = _FakeMessages(response)


class _ProviderError(Exception):
    def __init__(self, status_code: int):
        self.status_code = status_code


def _anthropic_response(text: str):
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        usage=SimpleNamespace(input_tokens=20, output_tokens=30, thinking_tokens=5),
    )


def test_prompt_is_deterministic_and_contains_only_spec_contract_material():
    for spec in ("F1-base", "F1-a", "F1-b", "F1-c", "F2-base", "F2-a", "F2-b", "F2-c"):
        prompt = build_prompt(spec)
        assert prompt == build_prompt(spec)
        assert prompt_hash(prompt) == prompt_hash(build_prompt(spec))
        assert "build_model(data)" in prompt
        assert "decision_expressions(model)" in prompt
        assert "single self-contained Python module" in prompt
        assert "solver" in prompt
    assert PROMPT_VERSION == "v2"
    assert "A company must decide which of its candidate facilities" in build_prompt("F1-base")
    assert "data[\"I\"]" not in build_prompt("F1-base")
    assert "P:" not in build_prompt("F1-base")
    assert "P:" in build_prompt("F1-a")
    assert '"ship": {(i, j): model.x[i, j]' in build_prompt("F1-base")
    assert '"prod": {(p, t): model.q[p, t]' in build_prompt("F2-base")
    assert "data[\"I\"]" not in build_prompt("F1-base")
    assert 'each mapped as follows' in build_prompt("F1-base", "v1")
    assert 'model.x[i, j]' not in build_prompt("F1-base", "v1")
    assert build_prompt("F1-base", "v1") == build_prompt("F1-base", prompt_version="v1")
    assert '"assign": {(i, j): model.z[i, j]' in build_prompt("F1-c")
    assert all('"(p, t)"' not in build_prompt(spec) for spec in ("F2-base", "F2-a", "F2-b", "F2-c"))


@pytest.mark.parametrize("response, expected", [
    ("```python\ndef build_model(data):\n    pass\n```", "def build_model(data):\n    pass\n"),
    ("```py\nx = 1\n```", "x = 1\n"),
    ("x = 1", "x = 1\n"),
])
def test_markdown_extraction(response, expected):
    assert extract_python_source(response) == expected


def test_generate_candidate_records_usage_cost_temperature_and_manifest(tmp_path):
    response_text = "```python\n# generated\n```"
    client = _FakeClient(_anthropic_response(response_text))
    generator = CandidateGenerator(GenerationConfig("anthropic"), client=client)
    records = generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                                     split="pilot", output_root=tmp_path)

    assert len(client.messages.calls) == 1
    call = client.messages.calls[0]
    assert call["model"] == "claude-haiku-5-5"
    assert "temperature" not in call
    assert records[0]["requested_temperature"] == 0.7
    assert records[0]["applied_temperature"] is None
    assert records[0]["prompt_version"] == "v2"
    assert records[0]["prompt_hash"] == prompt_hash(build_prompt("F1-base"))
    assert records[0]["raw_response"] == response_text
    assert records[0]["source"] == "# generated\n"
    assert records[0]["input_tokens"] == 20
    assert records[0]["output_tokens"] == 30
    assert records[0]["thinking_tokens"] == 5
    assert records[0]["estimated_usd"] == pytest.approx((20 * 0.10 + 30 * 0.50) / 1_000_000)
    assert records[0]["cache_hit"] is False

    manifest = tmp_path / "pilot" / "anthropic" / "manifest.jsonl"
    logged = json.loads(manifest.read_text().splitlines()[0])
    assert logged["raw_response"] == response_text
    assert logged["prompt_hash"] == records[0]["prompt_hash"]
    assert (tmp_path / "pilot" / "anthropic" / "F1-base" / "sample_01.py").read_text() == "# generated\n"


def test_haiku_provider_default_and_pilot_v2_split_are_recorded(tmp_path):
    client = _FakeClient(_anthropic_response("def build_model(data):\n    pass"))
    generator = CandidateGenerator(GenerationConfig("anthropic", temperature=None), client=client)
    records = generate_candidate_set(generator, specs=["F1-c"], samples_per_spec=1,
                                     split="pilot_v2", output_root=tmp_path)
    assert client.messages.calls[0]["model"] == "claude-haiku-5-5"
    assert "temperature" not in client.messages.calls[0]
    assert records[0]["requested_temperature"] is None
    assert records[0]["applied_temperature"] is None
    assert records[0]["prompt_version"] == "v2"
    assert "/pilot_v2/" in records[0]["candidate_path"]
    manifest_path = tmp_path / "pilot_v2" / "anthropic" / "manifest.jsonl"
    assert json.loads(manifest_path.read_text())["requested_temperature"] is None


def test_gemini_usage_thought_billing_temperature_and_model_version():
    class Models:
        def generate_content(self, **kwargs):
            self.kwargs = kwargs
            return SimpleNamespace(
                text="```python\nx = 1\n```", model_version="gemini-3.5-flash-lite-001",
                usage_metadata=SimpleNamespace(prompt_token_count=20, candidates_token_count=30,
                                               thoughts_token_count=5),
            )

    client = SimpleNamespace(models=Models())
    generator = CandidateGenerator(GenerationConfig("gemini"), client=client)
    result = generator.generate("F1-base")
    assert client.models.kwargs["config"]["temperature"] == 0.7
    assert result.applied_temperature == 0.7
    assert result.thinking_tokens == 5
    assert result.vendor_model_version == "gemini-3.5-flash-lite-001"
    assert result.estimated_usd == pytest.approx((20 * 0.3 + 35 * 2.5) / 1_000_000)


def test_resume_loads_existing_metadata_and_does_not_call_provider(tmp_path):
    client = _FakeClient(_anthropic_response("```python\nx = 1\n```"))
    generator = CandidateGenerator(GenerationConfig("anthropic"), client=client)
    first = generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                                   split="pilot", output_root=tmp_path)
    second = generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                                    split="pilot", output_root=tmp_path, resume=True)

    assert len(client.messages.calls) == 1
    assert second[0]["cache_hit"] is True
    assert second[0]["prompt_hash"] == first[0]["prompt_hash"]
    with pytest.raises(FileExistsError):
        generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                               split="pilot", output_root=tmp_path, resume=False)


def test_resume_recovers_source_after_manifest_first_interruption(tmp_path):
    client = _FakeClient(_anthropic_response("```python\nx = 1\n```"))
    generator = CandidateGenerator(GenerationConfig("anthropic"), client=client)
    generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                          split="pilot", output_root=tmp_path)
    source_path = tmp_path / "pilot" / "anthropic" / "F1-base" / "sample_01.py"
    source_path.unlink()

    resumed = generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                                     split="pilot", output_root=tmp_path, resume=True)

    assert len(client.messages.calls) == 1
    assert resumed[0]["cache_hit"] is True
    assert resumed[0]["recovered_source"] is True
    assert source_path.read_text() == "x = 1\n"


def test_resume_refuses_stale_model_or_temperature(tmp_path):
    client = _FakeClient(_anthropic_response("```python\nx = 1\n```"))
    generator = CandidateGenerator(GenerationConfig("anthropic"), client=client)
    generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                          split="pilot", output_root=tmp_path)
    changed = CandidateGenerator(GenerationConfig("anthropic", model="different-model"), client=client)

    with pytest.raises(ValueError, match="stale model_id"):
        generate_candidate_set(changed, specs=["F1-base"], samples_per_spec=1,
                               split="pilot", output_root=tmp_path, resume=True)


@pytest.mark.parametrize("status_code", [429, 503])
def test_transient_http_error_retries_with_exponential_backoff(tmp_path, status_code):
    class FlakyMessages:
        def __init__(self):
            self.calls = 0

        def create(self, **kwargs):
            self.calls += 1
            if self.calls < 3:
                raise _ProviderError(status_code)
            return _anthropic_response("```python\nx = 1\n```")

    client = SimpleNamespace(messages=FlakyMessages())
    delays = []
    generator = CandidateGenerator(GenerationConfig("anthropic", backoff_initial_s=0.25), client=client,
                                   sleep=delays.append)
    records = generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                                     split="pilot", output_root=tmp_path)

    assert client.messages.calls == 3
    assert delays == [0.25, 0.5]
    assert records[0]["error"] is None
    assert records[0]["source"] == "x = 1\n"


@pytest.mark.parametrize("faulty", [False, True], ids=["equivalent", "faulty"])
def test_generated_f1_candidates_run_in_hardened_sandbox(tmp_path, faulty):
    """Generate mocked provider output, prefill a tiny G2 cache, and run full candidate evaluation."""
    source = """\
import pyomo.environ as pyo

def build_model(data):
    m = pyo.ConcreteModel()
    m.I = pyo.Set(initialize=data['I'])
    m.J = pyo.Set(initialize=data['J'])
    m.y = pyo.Var(m.J, domain=pyo.Binary)
    m.x = pyo.Var(m.I, m.J, domain=pyo.NonNegativeReals)
    if not data.get('faulty'):
        m.dem = pyo.Constraint(m.I, rule=lambda m, i: sum(m.x[i, j] for j in m.J) == data['d'][i])
    m.cap = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= data['u'][j] * m.y[j])
    m.lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] <= min(data['d'][i], data['u'][j]) * m.y[j])
    m.obj = pyo.Objective(expr=sum(data['f'][j] * m.y[j] for j in m.J) +
                          sum(data['c'][i][j] * m.x[i, j] for i in m.I for j in m.J))
    return m

def decision_expressions(model):
    return {'open': {j: model.y[j] for j in model.J},
            'ship': {(i, j): model.x[i, j] for i in model.I for j in model.J}}
"""
    source = source.replace("if not data.get('faulty'):", "if True:" if not faulty else "if False:")
    response = _anthropic_response(f"```python\n{source}```")
    client = _FakeClient(response)
    generated = generate_candidate_set(
        CandidateGenerator(GenerationConfig("anthropic"), client=client),
        specs=["F1-base"], samples_per_spec=1, split="pilot", output_root=tmp_path,
    )
    candidate_path = Path(generated[0]["candidate_path"])
    raw_config = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "f1_f2_mutants.yaml").read_text())
    raw_config["specs"] = [entry for entry in raw_config["specs"] if entry["spec_id"] == "F1-base"]
    for pool in raw_config["pools"].values():
        pool["per_profile_default"] = 1
        pool["per_profile"] = {"R": 1}
    raw_config["eval"].update({"replicates": 1, "budgets": [1], "nominal_profile": "nominal"})
    raw_config["probes"]["enabled"] = False
    raw_config["output"].update({"dir": str(tmp_path / "g2-results"), "reference_cache": "reference_cache.json"})
    config_path = tmp_path / "tiny_g2.yaml"
    config_path.write_text(yaml.safe_dump(raw_config))

    precomputed = precompute_spec(str(config_path), "F1-base", with_probes=False)
    cfg = spec_config(str(config_path.resolve()), "F1-base")
    cfg.reference_cache_file.parent.mkdir(parents=True, exist_ok=True)
    cfg.reference_cache_file.write_text(json.dumps({
        "fingerprint": cfg.solver.fingerprint(solver_version()),
        "entries": precomputed["entries"],
    }))

    result = evaluate_llm_candidate(config_path, "F1-base", candidate_path,
                                    "mock-faulty" if faulty else "mock-equivalent", "anthropic",
                                    min_oracle_instances=0)

    assert result["v0_status"] == "pass"
    assert result["oracle_label"] == ("oracle_faulty" if faulty else "oracle_equivalent")
    assert result["reference_cache_misses_during_preflight"] == 0
    assert result["reference_cache"]["misses"] == 0
    validators = {row["validator"]: row for row in result["validator_results"]}
    assert {"V1", "V2", "V3", "V4", "V5"}.issubset(validators)
    if faulty:
        assert result["first_counterexample"] is not None
        assert validators["V2"]["flagged"] is True


def test_resume_rejects_split_or_provider_path_collision(tmp_path):
    client = _FakeClient(_anthropic_response("```python\nx = 1\n```"))
    generator = CandidateGenerator(GenerationConfig("anthropic"), client=client)
    generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                          split="pilot", output_root=tmp_path)
    full_records = generate_candidate_set(generator, specs=["F1-base"], samples_per_spec=1,
                                          split="full", output_root=tmp_path, resume=True)
    assert full_records[0]["cache_hit"] is False
    assert len(client.messages.calls) == 2


def test_preflight_refuses_incomplete_g2_reference_cache(tmp_path):
    from optval.llm.evaluation import preflight_cache

    repo_root = Path(__file__).resolve().parents[1]
    raw = yaml.safe_load((repo_root / "configs" / "f1_f2_mutants.yaml").read_text())
    raw["specs"] = [entry for entry in raw["specs"] if entry["spec_id"] == "F1-base"]
    for pool in raw["pools"].values():
        pool["per_profile_default"] = 1
        pool["per_profile"] = {"R": 1}
    raw["eval"].update({"replicates": 1, "budgets": [1], "nominal_profile": "nominal"})
    raw["probes"]["enabled"] = False
    raw["output"].update({"dir": str(tmp_path / "results"), "reference_cache": "reference_cache.json"})
    config_path = tmp_path / "tiny_g2.yaml"
    config_path.write_text(yaml.safe_dump(raw))

    report = preflight_cache(config_path, ["F1-base"], min_oracle_instances=0)

    assert report["ready"] is False
    assert report["specs"]["F1-base"]["required_entries"] > 0
    assert report["specs"]["F1-base"]["missing_entries"] == report["specs"]["F1-base"]["required_entries"]


def test_reuse_evaluation_requires_matching_oracle_pool(tmp_path, monkeypatch):
    from dataclasses import replace

    repo_root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(repo_root))
    from experiments.run_llm_eval import EVALUATION_VERSION, _resume_evaluation, _write_replay, load_config
    from optval.solver import solver_version

    config = replace(load_config(repo_root / "configs" / "llm_pilot.yaml"), output_dir=tmp_path)
    candidate = {
        "candidate_id": "pilot/anthropic/F1-base/sample_01", "spec_id": "F1-base", "v0_status": "pass",
        "validator_results": [{"validator": "V2+X", "budget": 1}],
        "oracle_records": [{"instance_id": "F1-base/oracle/R/000"}],
        "eval_records": [{"instance_id": "F1-base/eval/R/000"}],
        "ref_free_eval": [{"instance_id": "F1-base/eval/R/000"}],
    }
    metadata = {
        "config_hash": config.config_hash, "reference_config_hash": "reference",
        "solver": solver_version(), "evaluation_version": EVALUATION_VERSION, "run_id": "fixture",
    }
    _write_replay(tmp_path / "runs.jsonl", metadata, [], [candidate])

    _, stale = _resume_evaluation(config, "reference", {"F1-base": 2})
    assert not stale
    _, matching = _resume_evaluation(config, "reference", {"F1-base": 1})
    cached = matching[candidate["candidate_id"]]
    assert cached["oracle_records"] == candidate["oracle_records"]
    assert cached["validator_results"][0]["profile"] == "R"


@pytest.mark.parametrize("split", ["pilot", "pilot_v2"])
def test_cost_projection_uses_completed_pilot_cohort_after_resume(split):
    from optval.llm.reporting import build_summary

    calls = [
        {"provider": provider, "attempts": 1, "cache_hit": True, "estimated_usd": price}
        for provider, price in (("anthropic", 0.02), ("gemini", 0.01))
        for _ in range(8)
    ]
    summary = build_summary([], calls, mode=split, wall_time_s=1, metadata={"planned_candidates": 16})
    assert summary["cohort_observed_list_price_usd"] == pytest.approx(0.24)
    assert summary["new_incurred_api_attempts"] == 0
    assert summary["projected_full_128_cost_usd"] == pytest.approx(1.92)
    assert summary["gate_checks"]["K3_original_gate"]["status"] == "pilot_sample_only"
