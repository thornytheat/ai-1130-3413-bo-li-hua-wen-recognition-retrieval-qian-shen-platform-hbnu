from .contracts import BlindPairs


def calculate(request: BlindPairs) -> dict:
    blind = request.blind
    eligible, excluded = [], []
    for row in sorted(blind, key=lambda r: (r["era"], r["comparison"])):
        if not row["blind"]:
            reason = "label-visible"
        elif not all(
            row[k].strip() for k in ("candidate", "baseline", "reference", "era")
        ):
            reason = "missing-pattern"
        else:
            eligible.append(row)
            continue
        excluded.append({"comparison": row["comparison"], "reason": reason})
    return {"eligible_pairs": eligible, "unblinded": excluded}


def make_blind_pairs_receipt(request: BlindPairs, output: dict) -> dict:
    if not (
        len(output["eligible_pairs"]) + len(output["unblinded"]) == len(request.blind)
    ):
        raise ValueError("blind_pairs 结果无法与业务输入对账")
    return {
        "admitted": len(output["eligible_pairs"]),
        "visible_variant_pages": [
            r["comparison"]
            for r in output["unblinded"]
            if r["reason"] == "label-visible"
        ],
        "entered_archive_eras": sorted({r["era"] for r in output["eligible_pairs"]}),
        "incomplete_pair_pages": [
            r["comparison"]
            for r in output["unblinded"]
            if r["reason"] == "missing-pattern"
        ],
        "full_blind_ledger": len(request.blind),
        "candidate_pattern_ids": sorted(
            {r["candidate"] for r in output["eligible_pairs"]}
        ),
        "comparison_baseline_ids": sorted(
            {r["baseline"] for r in output["eligible_pairs"]}
        ),
    }
