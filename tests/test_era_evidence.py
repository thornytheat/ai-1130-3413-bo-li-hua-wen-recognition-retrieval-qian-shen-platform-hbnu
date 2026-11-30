from copy import deepcopy

import pytest

from glass_judges.era_evidence.contracts import StageInputError
from glass_judges.era_evidence.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "verdicts": [
        {
            "baseline": "SG-B",
            "baseline_credit": 0,
            "baseline_version": "v1",
            "candidate": "SG-A",
            "candidate_credit": 2,
            "comparison": "P1",
            "era": "1930",
            "reference": "SG-A",
            "result": "win",
            "delta": 2,
            "misidentified": False,
        },
        {
            "baseline": "SG-B",
            "baseline_credit": 0,
            "baseline_version": "v1",
            "candidate": "SG-X",
            "candidate_credit": 1,
            "comparison": "P3",
            "era": "1930",
            "reference": "SG-A",
            "result": "win",
            "delta": 1,
            "misidentified": True,
        },
        {
            "baseline": "SG-C",
            "baseline_credit": 2,
            "baseline_version": "v2",
            "candidate": "SG-C",
            "candidate_credit": 2,
            "comparison": "P2",
            "era": "1960",
            "reference": "SG-C",
            "result": "tie",
            "delta": 0,
            "misidentified": False,
        },
    ],
    "min_pair_count": 1,
    "allowed_losses": 0,
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_era_evidence_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "eras.0.misfits") == ["P3"]
    assert value_at(data, "eras.0.baseline_version") == "v1"
    assert value_at(data, "eras.1.status") == "clear"
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_small_era_does_not_borrow_samples(inputs):
    change = {"min_pair_count": 2}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "eras.0.status") == "clear"
    assert value_at(data, "eras.1.status") == "insufficient"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_version_shortfall_cannot_borrow_from_the_other_version(inputs):
    late = {
        "baseline": "SG-C",
        "baseline_credit": 2,
        "baseline_version": "v2",
        "candidate": "SG-C",
        "candidate_credit": 2,
        "comparison": "P4",
        "era": "1930",
        "reference": "SG-C",
        "result": "tie",
        "delta": 0,
        "misidentified": False,
    }
    inputs["verdicts"].append(late)
    inputs["min_pair_count"] = 2
    data = execute(inputs)
    # 1930 年代共三页，但 v2 切片只有一页，不得拿 v1 的两页凑门槛
    assert value_at(data, "eras.0.status") == "clear"
    assert value_at(data, "eras.1.era") == "1930"
    assert value_at(data, "eras.1.baseline_version") == "v2"
    assert value_at(data, "eras.1.reviewed") == 1
    assert value_at(data, "eras.1.status") == "insufficient"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["observations"]["weak_archival_groups"] == [
        "1930:v2",
        "1960:v2",
    ]


def test_no_eras_delivers_empty_review(inputs):
    change = {"verdicts": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "eras") == []
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_partial_match_is_reported_even_as_win(inputs):
    change = {"allowed_losses": 5}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "eras.0.misfits") == ["P3"]
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_verdicts_is_a_contract_failure(inputs):
    inputs.pop("verdicts")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "era_evidence"
    assert invalid.value.fields == [{"field": "verdicts", "kind": "missing"}]
    assert "verdicts" in schema()["required"]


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
