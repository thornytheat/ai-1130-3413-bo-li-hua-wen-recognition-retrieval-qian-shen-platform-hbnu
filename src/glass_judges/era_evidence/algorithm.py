from .contracts import EraEvidence
from collections import defaultdict


def calculate(request: EraEvidence) -> dict:
    verdicts = request.verdicts
    min_pair_count = request.min_pair_count
    allowed_losses = request.allowed_losses
    grouped = defaultdict(list)
    for item in verdicts:
        grouped[(item["era"], item["baseline_version"])].append(item)
    eras = []
    for (name, version), rows in sorted(grouped.items()):
        losses = sum(r["result"] == "loss" for r in rows)
        status = (
            "insufficient"
            if len(rows) < min_pair_count
            else "regression"
            if losses > allowed_losses
            else "clear"
        )
        eras.append(
            {
                "era": name,
                "baseline_version": version,
                "reviewed": len(rows),
                "losses": losses,
                "status": status,
                "misfits": [r["comparison"] for r in rows if r["misidentified"]],
            }
        )
    return {"eras": eras}


def make_era_evidence_receipt(request: EraEvidence, output: dict) -> dict:
    if not (sum(row["reviewed"] for row in output["eras"]) == len(request.verdicts)):
        raise ValueError("era_evidence 结果无法与业务输入对账")
    return {
        "era_baseline_slices": len(output["eras"]),
        "minimum_evidence_per_slice": request.min_pair_count,
        "max_allowed_regressions": request.allowed_losses,
        "weak_archival_groups": [
            r["era"] + ":" + r["baseline_version"]
            for r in output["eras"]
            if r["status"] == "insufficient"
        ],
        "darkroom_recheck_pages": [
            page for row in output["eras"] for page in row["misfits"]
        ],
        "regressions_by_manufacture_period": {
            r["era"] + ":" + r["baseline_version"]: r["losses"] for r in output["eras"]
        },
        "clear_craft_slices": [
            r["era"] + ":" + r["baseline_version"]
            for r in output["eras"]
            if r["status"] == "clear"
        ],
    }
