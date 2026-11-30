from .contracts import InspectionForm


def calculate(request: InspectionForm) -> dict:
    eras = request.eras
    missing_labels = request.missing_labels
    unblinded = request.unblinded
    reruns = request.reruns
    tally = request.tally
    min_win_advantage = request.min_win_advantage
    batch = request.batch
    flags = [
        r["era"] + ":" + r["baseline_version"] + ":" + r["status"]
        for r in eras
        if r["status"] != "clear"
    ]
    if not eras or missing_labels or unblinded:
        flags.append("evidence-incomplete")
    net_by_version = {
        row["baseline_version"]: row["win"] - row["loss"] for row in tally
    }
    if not tally or any(
        net <= min_win_advantage for net in net_by_version.values()
    ):
        flags.append("advantage-not-established")
    return {
        "decision": "sign-inspection" if not flags else "return-inspection",
        "reason": "blind-review-complete" if not flags else flags[0],
        "flags": flags,
        "handoff": {
            "form_id": batch,
            "era_evidence": eras,
            "win_advantage": net_by_version,
            "label_gaps": missing_labels,
            "unblinded": unblinded,
            "reruns": reruns,
        },
    }


def make_inspection_form_receipt(request: InspectionForm, output: dict) -> dict:
    if not ((output["decision"] == "sign-inspection") == (not output["flags"])):
        raise ValueError("inspection_form 结果无法与业务输入对账")
    return {
        "review_blocks": len(output["flags"]),
        "archive_form_number": request.batch,
        "required_candidate_advantage": request.min_win_advantage,
        "signature_allowed": output["decision"] == "sign-inspection",
        "unchecked_catalog_pages": len(request.missing_labels),
        "net_wins_observed": output["handoff"]["win_advantage"],
        "baseline_catalog_editions": sorted(output["handoff"]["win_advantage"]),
        "must_reblind": [r["comparison"] for r in request.unblinded],
        "set_aside_reruns": [r["comparison"] for r in request.reruns],
    }
