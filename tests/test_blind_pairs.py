from copy import deepcopy

import pytest

from glass_judges.blind_pairs.contracts import StageInputError
from glass_judges.blind_pairs.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "blind": [
        {
            "comparison": "P1",
            "era": "1930",
            "reference": "SG-A",
            "candidate": "SG-A",
            "baseline": "SG-B",
            "blind": True,
        },
        {
            "comparison": "P2",
            "era": "1960",
            "reference": "SG-C",
            "candidate": "SG-C",
            "baseline": "SG-C",
            "blind": True,
        },
        {
            "comparison": "P3",
            "era": "1930",
            "reference": "SG-A",
            "candidate": "SG-X",
            "baseline": "SG-B",
            "blind": True,
        },
    ]
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_blind_pairs_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "eligible_pairs.0.comparison") == "P1"
    assert value_at(data, "unblinded") == []
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_visible_ground_truth_cannot_appear_in_metrics(inputs):
    change = {
        "blind": [
            {
                "comparison": "P1",
                "era": "1930",
                "reference": "A",
                "candidate": "A",
                "baseline": "A",
                "blind": False,
            }
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "eligible_pairs") == []
    assert value_at(data, "unblinded.0.reason") == "label-visible"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_whitespace_candidate_is_missing(inputs):
    change = {
        "blind": [
            {
                "comparison": "P1",
                "era": "1930",
                "reference": "A",
                "candidate": " ",
                "baseline": "A",
                "blind": True,
            }
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "unblinded.0.reason") == "missing-pattern"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_empty_batch_has_no_blind_records(inputs):
    change = {"blind": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "eligible_pairs") == []
    assert value_at(data, "unblinded") == []
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_blind_is_a_contract_failure(inputs):
    inputs.pop("blind")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "blind_pairs"
    assert invalid.value.fields == [{"field": "blind", "kind": "missing"}]
    assert "blind" in schema()["required"]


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
