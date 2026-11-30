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
            "baseline_version": "v1",
            "reference": "SG-A",
            "candidate": "SG-A",
            "baseline": "SG-B",
            "blind": True,
        },
        {
            "comparison": "P2",
            "era": "1960",
            "baseline_version": "v2",
            "reference": "SG-C",
            "candidate": "SG-C",
            "baseline": "SG-C",
            "blind": True,
        },
        {
            "comparison": "P3",
            "era": "1930",
            "baseline_version": "v1",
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
    assert value_at(data, "reruns") == []
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_visible_ground_truth_cannot_appear_in_metrics(inputs):
    change = {
        "blind": [
            {
                "comparison": "P1",
                "era": "1930",
                "baseline_version": "v1",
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
                "baseline_version": "v1",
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


def test_blank_baseline_version_is_missing_evidence(inputs):
    inputs["blind"][0]["baseline_version"] = " "
    data = execute(inputs)
    assert value_at(data, "unblinded.0.comparison") == "P1"
    assert value_at(data, "unblinded.0.reason") == "missing-pattern"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_late_rerun_record_is_not_scored_twice(inputs):
    rerun = dict(inputs["blind"][0])
    inputs["blind"].append(rerun)
    data = execute(inputs)
    admitted = value_at(data, "eligible_pairs")
    assert [row["comparison"] for row in admitted].count("P1") == 1
    assert value_at(data, "reruns") == [{"comparison": "P1", "reason": "rerun"}]
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["observations"]["rerun_pages"] == ["P1"]


def test_first_record_of_a_page_stands_over_late_supplement(inputs):
    supplement = dict(inputs["blind"][0])
    supplement.update({"candidate": "SG-B", "baseline_version": "v2"})
    inputs["blind"].append(supplement)
    data = execute(inputs)
    kept = next(
        row for row in value_at(data, "eligible_pairs") if row["comparison"] == "P1"
    )
    assert kept["candidate"] == "SG-A"
    assert kept["baseline_version"] == "v1"
    assert value_at(data, "reruns.0.comparison") == "P1"


def test_empty_batch_has_no_blind_records(inputs):
    change = {"blind": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "eligible_pairs") == []
    assert value_at(data, "unblinded") == []
    assert value_at(data, "reruns") == []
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
