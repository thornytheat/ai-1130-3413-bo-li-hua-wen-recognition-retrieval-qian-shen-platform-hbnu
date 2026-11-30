from copy import deepcopy

import pytest

from glass_judges.pattern_labels.contracts import StageInputError
from glass_judges.pattern_labels.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "eligible_pairs": [
        {
            "baseline": "SG-B",
            "baseline_version": "v1",
            "blind": True,
            "candidate": "SG-A",
            "comparison": "P1",
            "era": "1930",
            "reference": "SG-A",
        },
        {
            "baseline": "SG-B",
            "baseline_version": "v1",
            "blind": True,
            "candidate": "SG-X",
            "comparison": "P3",
            "era": "1930",
            "reference": "SG-A",
        },
        {
            "baseline": "SG-C",
            "baseline_version": "v2",
            "blind": True,
            "candidate": "SG-C",
            "comparison": "P2",
            "era": "1960",
            "reference": "SG-C",
        },
    ],
    "patterns": [
        {"code": "SG-A", "family": "reed"},
        {"code": "SG-B", "family": "ripple"},
        {"code": "SG-C", "family": "wired"},
        {"code": "SG-X", "family": "reed"},
    ],
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_pattern_labels_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "compared.0.candidate_credit") == 2
    assert value_at(data, "compared.1.candidate_credit") == 1
    assert value_at(data, "missing_labels") == []
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_baseline_version_travels_with_each_compared_page(inputs):
    data = execute(inputs)
    assert value_at(data, "compared.0.baseline_version") == "v1"
    assert value_at(data, "compared.2.baseline_version") == "v2"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_unknown_pattern_is_not_a_confirmed_mismatch(inputs):
    change = {"patterns": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "compared") == []
    assert value_at(data, "missing_labels.0.unknown") == ["SG-A", "SG-B"]
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_family_similarity_gives_partial_not_full_credit(inputs):
    change = {
        "patterns": [
            {"code": "SG-A", "family": "reed"},
            {"code": "SG-B", "family": "reed"},
            {"code": "SG-C", "family": "wired"},
            {"code": "SG-X", "family": "reed"},
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "compared.0.baseline_credit") == 1
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_no_pairs_means_no_grades(inputs):
    change = {"eligible_pairs": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "compared") == []
    assert value_at(data, "missing_labels") == []
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_eligible_pairs_is_a_contract_failure(inputs):
    inputs.pop("eligible_pairs")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "pattern_labels"
    assert invalid.value.fields == [{"field": "eligible_pairs", "kind": "missing"}]
    assert "eligible_pairs" in schema()["required"]


def test_reinspection_preserves_the_original_document(inputs):
    original = deepcopy(inputs)
    first = inspect(inputs)
    reordered = dict(reversed(tuple(inputs.items())))
    second = inspect({**reordered, "unrelated_document_reference": "R-extern"})
    assert first == second
    assert inputs == original
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64


def test_result_edits_do_not_contaminate_a_second_review(inputs):
    prior = inspect(inputs)
    expected = deepcopy(prior)
    prior["data"].clear()
    prior["observations"].clear()
    assert inspect(inputs) == expected
    assert set(expected["inputs"]) == inputs.keys()
