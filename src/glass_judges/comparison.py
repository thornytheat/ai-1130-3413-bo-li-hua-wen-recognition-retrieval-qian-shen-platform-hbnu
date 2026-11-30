from .workflow import run


def compare(original: dict, amendment: dict) -> dict:
    baseline, revised = run(original), run(amendment)
    entries = []
    for prior, update in zip(baseline["stages"], revised["stages"], strict=True):
        if prior["output_sha256"] != update["output_sha256"]:
            entries.append(
                {
                    "stage": prior["stage"],
                    "before": prior["data"],
                    "after": update["data"],
                }
            )
    before, after = baseline["result"], revised["result"]
    return dict(
        before=before,
        after=after,
        changes=entries,
        first_changed_stage=entries[0]["stage"] if entries else None,
        decisions_differ=before["decision"] != after["decision"],
        action=business_action(before, after),
    )


def business_action(before, after):
    form = after["handoff"]
    requested = []
    for era in form["era_evidence"]:
        if era["status"] != "clear":
            requested.append(
                {
                    "era": era["era"],
                    "baseline_version": era["baseline_version"],
                    "losses": era["losses"],
                    "reviewed": era["reviewed"],
                }
            )
    return {
        "print_authorized": after["decision"] == "sign-inspection",
        "form_id": form["form_id"],
        "recheck_eras": requested,
        "restore_blind_sources": form["unblinded"],
        "fill_missing_patterns": form["label_gaps"],
        "set_aside_reruns": form["reruns"],
        "net_advantage": form["win_advantage"],
    }
