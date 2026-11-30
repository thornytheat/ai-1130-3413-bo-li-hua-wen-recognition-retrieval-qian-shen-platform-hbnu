from copy import deepcopy

import pytest

from glass_judges.inspection_form.contracts import StageInputError
from glass_judges.inspection_form.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "eras": [
        {
            "era": "1930",
            "reviewed": 2,
            "losses": 0,
            "status": "clear",
            "misfits": ["P3"],
        },
        {"era": "1960", "reviewed": 1, "losses": 0, "status": "clear", "misfits": []},
    ],
    "missing_labels": [],
    "unblinded": [],
    "tally": {"win": 2, "loss": 0, "tie": 1},
    "min_win_advantage": 1,
    "batch": "GL-112",
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_inspection_form_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "decision") == "sign-inspection"
    assert value_at(data, "handoff.form_id") == "GL-112"
    assert value_at(data, "handoff.win_advantage") == 2
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_equal_to_minimum_does_not_exceed_review_requirement(inputs):
    change = {"min_win_advantage": 2}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "decision") == "return-inspection"
    assert value_at(data, "reason") == "advantage-not-established"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_no_era_blocks_even_when_global_review_claims_wins(inputs):
    change = {"eras": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "decision") == "return-inspection"
    assert value_at(data, "reason") == "evidence-incomplete"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_unknown_pattern_prevents_handoff_signature(inputs):
    change = {"missing_labels": [{"comparison": "P9", "unknown": ["X"]}]}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "reason") == "evidence-incomplete"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_eras_is_a_contract_failure(inputs):
    inputs.pop("eras")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "inspection_form"
    assert invalid.value.fields == [{"field": "eras", "kind": "missing"}]
    assert "eras" in schema()["required"]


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
