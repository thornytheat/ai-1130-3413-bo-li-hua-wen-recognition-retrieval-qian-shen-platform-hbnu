from copy import deepcopy

import pytest

from glass_judges.pair_verdict.contracts import StageInputError
from glass_judges.pair_verdict.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "compared": [
        {
            "comparison": "P1",
            "era": "1930",
            "baseline_version": "v1",
            "candidate_credit": 2,
            "baseline_credit": 0,
            "candidate": "SG-A",
            "baseline": "SG-B",
            "reference": "SG-A",
        },
        {
            "comparison": "P3",
            "era": "1930",
            "baseline_version": "v1",
            "candidate_credit": 1,
            "baseline_credit": 0,
            "candidate": "SG-X",
            "baseline": "SG-B",
            "reference": "SG-A",
        },
        {
            "comparison": "P2",
            "era": "1960",
            "baseline_version": "v2",
            "candidate_credit": 2,
            "baseline_credit": 2,
            "candidate": "SG-C",
            "baseline": "SG-C",
            "reference": "SG-C",
        },
    ]
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_pair_verdict_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "tally.0.baseline_version") == "v1"
    assert value_at(data, "tally.0.win") == 2
    assert value_at(data, "tally.1.baseline_version") == "v2"
    assert value_at(data, "tally.1.tie") == 1
    assert value_at(data, "verdicts.1.misidentified") == True
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_tallies_never_merge_the_two_baselines(inputs):
    data = execute(inputs)
    tally = value_at(data, "tally")
    assert [row["baseline_version"] for row in tally] == ["v1", "v2"]
    assert all(
        set(row) == {"baseline_version", "win", "loss", "tie"} for row in tally
    )
    assert value_at(data, "tally.0.win") + value_at(data, "tally.1.win") == 2
    reviewed = inspect(inputs)
    assert reviewed["observations"]["advantages_by_version"] == {"v1": 2, "v2": 0}


def test_tie_does_not_read_as_two_wins(inputs):
    change = {
        "compared": [
            {
                "comparison": "P0",
                "era": "1930",
                "baseline_version": "v1",
                "candidate_credit": 1,
                "baseline_credit": 1,
                "candidate": "G",
                "baseline": "G",
                "reference": "X",
            }
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "tally.0.tie") == 1
    assert value_at(data, "tally.0.win") == 0
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_explicit_loss_has_negative_margin(inputs):
    change = {
        "compared": [
            {
                "comparison": "P0",
                "era": "1930",
                "baseline_version": "v1",
                "candidate_credit": 0,
                "baseline_credit": 2,
                "candidate": "G",
                "baseline": "X",
                "reference": "X",
            }
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "verdicts.0.delta") == -2
    assert value_at(data, "tally.0.loss") == 1
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_no_comparisons_have_zero_tally(inputs):
    change = {"compared": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "tally") == []
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_compared_is_a_contract_failure(inputs):
    inputs.pop("compared")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "pair_verdict"
    assert invalid.value.fields == [{"field": "compared", "kind": "missing"}]
    assert "compared" in schema()["required"]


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
