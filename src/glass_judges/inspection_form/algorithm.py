from .contracts import InspectionForm


def calculate(request: InspectionForm) -> dict:
    eras = request.eras
    missing_labels = request.missing_labels
    unblinded = request.unblinded
    tally = request.tally
    min_win_advantage = request.min_win_advantage
    batch = request.batch
    flags = [r["era"] + ":" + r["status"] for r in eras if r["status"] != "clear"]
    if not eras or missing_labels or unblinded:
        flags.append("evidence-incomplete")
    net = tally["win"] - tally["loss"]
    if net <= min_win_advantage:
        flags.append("advantage-not-established")
    return {
        "decision": "sign-inspection" if not flags else "return-inspection",
        "reason": "blind-review-complete" if not flags else flags[0],
        "flags": flags,
        "handoff": {
            "form_id": batch,
            "era_evidence": eras,
            "win_advantage": net,
            "label_gaps": missing_labels,
            "unblinded": unblinded,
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
        "must_reblind": [r["comparison"] for r in request.unblinded],
    }
