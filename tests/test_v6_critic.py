import inspect
import json
import re
from pathlib import Path

import pytest

from optval.validators.v6_critic import (
    Candidate,
    CriticVerdict,
    aggregate_votes,
    build_batch_request,
    build_batch_requests,
    load_candidate_cohort,
    make_custom_id,
    parse_critic_response,
    sanitize_python_source,
)


def test_sanitizer_removes_comments_docstrings_and_leaking_identifiers():
    source = '''"""module mutant A1"""
def mutate_A1(data):
    """bug: wrong domain"""
    # control N2, omit and flip
    drop_A1 = data["value"]
    return drop_A1
'''
    sanitized = sanitize_python_source(source)
    assert "mutant" not in sanitized.lower()
    assert "control" not in sanitized.lower()
    assert "A1" not in sanitized
    assert "wrong" not in sanitized.lower()
    assert "drop" not in sanitized.lower()
    assert '"""' not in sanitized
    ast_source = compile(sanitized, "<sanitized>", "exec")
    assert ast_source


@pytest.mark.parametrize("source", ["def f(:", "not valid python!"])
def test_sanitizer_rejects_invalid_python(source):
    with pytest.raises(ValueError):
        sanitize_python_source(source)


def test_custom_ids_valid_and_distinct_for_all_1300_slots():
    ids = [make_custom_id(f"full/{i:03d}/spec_A1", vote) for i in range(260) for vote in range(5)]
    assert len(set(ids)) == 1300
    assert all(re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value) for value in ids)
    assert all("A1" not in value and "mutant" not in value.lower() for value in ids)


def test_batch_request_has_frozen_protocol_and_no_identity_metadata():
    candidate = Candidate(
        "private/full/F1-base/sample_01", "F1-base",
        "def build_model(data):\n    return data\n", "oracle_faulty", "generator-x",
    )
    request = build_batch_request(candidate, 2)
    params = request["params"]
    assert params["model"] == "claude-sonnet-5-5"
    assert "temperature" not in params
    assert params["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert len(params["messages"]) == 1
    payload = json.loads(params["messages"][0]["content"])
    assert set(payload) == {"specification", "data_schema", "code", "objective_unit_factor"}
    assert "candidate_id" not in json.dumps(payload)
    assert "oracle_faulty" not in json.dumps(payload)


def test_build_batch_requests_creates_five_unique_requests_per_candidate():
    candidate = Candidate("candidate-1", "F1-base", "def f():\n    return 1", "REF")
    requests = build_batch_requests([candidate])
    assert len(requests) == 5
    assert len({request["custom_id"] for request in requests}) == 5


@pytest.mark.parametrize("text,expected", [
    ('{"verdict":"faulty","primary_class":"A1","rationale":"domain relaxes y"}', "faulty"),
    ('```json\n{"verdict":"correct","primary_class":"none","rationale":"constraints match"}\n```', "correct"),
    ('{"verdict":"unknown","primary_class":"none","rationale":"x"}', None),
    ('{"verdict":"faulty","primary_class":"A1","rationale":""}', None),
    ('{"verdict":[],"primary_class":"A1","rationale":"x"}', None),
    ('{"verdict":"correct","verdict":"faulty","primary_class":"A1","rationale":"x"}', None),
    ('```json\n{"verdict":"correct","primary_class":"none","rationale":"x"}', None),
    ('[]', None),
    ('not json', None),
])
def test_parser_accepts_only_valid_schema(text, expected):
    parsed = parse_critic_response(text)
    assert (parsed.verdict if parsed else None) == expected


def test_majority_vote_and_localization_tie():
    votes = [
        CriticVerdict("faulty", "A1", "a"),
        CriticVerdict("faulty", "A1", "b"),
        CriticVerdict("faulty", "B1", "c"),
        CriticVerdict("correct", "none", "d"),
        None,
    ]
    summary = aggregate_votes(votes)
    assert summary.verdict == "faulty"
    assert summary.primary_class == "A1"
    assert summary.class_tie is False
    assert summary.invalid_vote_count == 1


def test_majority_faulty_class_tie_is_unresolved_localization():
    votes = [CriticVerdict("faulty", label, label) for label in ("A1", "B1", "C1", "correct", "correct")]
    # Keep the five slots valid under the response schema.
    votes[3] = CriticVerdict("correct", "none", "correct")
    votes[4] = CriticVerdict("correct", "none", "correct")
    result = aggregate_votes(votes)
    assert result.verdict == "faulty"
    assert result.primary_class is None
    assert result.class_tie


def test_all_registered_mutant_and_control_wrappers_sanitize_without_hint_tokens():
    from optval.mutants import f1_mutants, f2_mutants
    from optval.families import f1_cflp, f2_clsp

    registries = (f1_mutants.MUTANTS, f1_mutants.CONTROLS, f2_mutants.MUTANTS, f2_mutants.CONTROLS)
    mutant_count = sum(len(by_name) for registry in (f1_mutants.MUTANTS, f2_mutants.MUTANTS)
                       for by_name in registry.values())
    control_count = sum(len(by_name) for registry in (f1_mutants.CONTROLS, f2_mutants.CONTROLS)
                        for by_name in registry.values())
    assert mutant_count == 106
    assert control_count == 33
    assert control_count + len(f1_cflp.SPEC_IDS) + len(f2_clsp.SPEC_IDS) == 41
    assert len(registries) == 4
    for module in (f1_mutants, f2_mutants, f1_cflp, f2_clsp):
        code = sanitize_python_source(inspect.getsource(module))
        assert not re.search(r"(?i)mutant|control|bug|wrong|drop|omit|flip|\b[abcde][1-3]\b|\bD4\b|\bn[1-5]\b", code)


def test_full_cohort_materializes_260_sanitized_sources_when_local_run_is_available():
    root = Path(__file__).resolve().parents[1]
    if not (root / "results" / "llm_full" / "runs.jsonl").exists():
        pytest.skip("local full-run manifest is not included in this checkout")
    cohort = load_candidate_cohort(root)
    assert len(cohort) == 260
    counts = {name: sum(candidate.cohort == name for candidate in cohort)
              for name in ("mutant", "control", "llm")}
    assert counts == {"mutant": 106, "control": 41, "llm": 113}
    requests = build_batch_requests(cohort)
    assert len(requests) == 1300
    for candidate in cohort:
        sanitized = sanitize_python_source(candidate.source)
        assert not re.search(
            r"(?i)mutant|control|bug|wrong|drop|omit|flip|\b[abcde][1-3]\b|\bD4\b|\bn[1-5]\b",
            sanitized,
        )


def test_controlled_sources_preserve_the_registered_models_on_nominal_data():
    import importlib

    import pyomo.environ as pyo

    from optval.config import load_multi_config
    from optval.experiment import load_benchmark
    from optval.interface import load_candidate as load_model_candidate
    from optval.validators.v6_critic import load_candidate_cohort

    root = Path(__file__).resolve().parents[1]
    cohort = load_candidate_cohort(root)
    controlled = [candidate for candidate in cohort if candidate.cohort != "llm"]
    multi = load_multi_config(root / "configs" / "f1_f2_mutants.yaml")
    fixtures = {}
    registry = {}
    for spec_id, spec_config in multi.specs.items():
        benchmark = load_benchmark(spec_config.mutants_file, spec_id)
        generator = importlib.import_module(spec_config.generator_module)
        sizes = generator.Sizes.from_config(spec_config.generator)
        fixtures[spec_id] = generator.generate("nominal", 3131300 + len(fixtures), sizes, spec_id)
        registry[spec_id] = {item.candidate_id: item for item in benchmark.all_specs}

    def signature(model):
        variables = []
        for component in model.component_objects(pyo.Var, active=True):
            for index in component:
                variable = component[index]
                variables.append((component.local_name, index, str(variable.domain),
                                  str(variable.lb), str(variable.ub)))
        constraints = []
        for component in model.component_objects(pyo.Constraint, active=True):
            for index in component:
                constraint = component[index]
                constraints.append((index, str(constraint.body),
                                    pyo.value(constraint.lower) if constraint.has_lb() else None,
                                    pyo.value(constraint.upper) if constraint.has_ub() else None))
        objectives = [(str(obj.expr), str(obj.sense)) for obj in model.component_data_objects(pyo.Objective, active=True)]
        return sorted(variables, key=repr), sorted(constraints, key=repr), objectives

    for candidate in controlled:
        spec_id, candidate_name = candidate.candidate_id.split("/", 1)
        actual = load_model_candidate(registry[spec_id][candidate_name].ref)
        namespace = {"__name__": "v6_candidate"}
        exec(compile(candidate.source, f"<{candidate.candidate_id}>", "exec"), namespace)
        data = fixtures[spec_id]
        extracted = namespace["build_model"](data)
        registered = actual.build_model(data)
        assert signature(extracted) == signature(registered), candidate.candidate_id
