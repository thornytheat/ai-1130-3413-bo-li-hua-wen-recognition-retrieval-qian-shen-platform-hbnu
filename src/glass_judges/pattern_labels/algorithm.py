from .contracts import PatternLabels


def calculate(request: PatternLabels) -> dict:
    eligible_pairs = request.eligible_pairs
    patterns = request.patterns
    family = {row["code"]: row["family"] for row in patterns}
    comparisons, missing = [], []
    for comparison in eligible_pairs:
        keys = [comparison[k] for k in ("reference", "candidate", "baseline")]
        if unknown := sorted(set(keys) - family.keys()):
            missing.append({"comparison": comparison["comparison"], "unknown": unknown})
            continue
        truth, a, b = keys

        def credit(guess):
            return 2 if guess == truth else int(family[guess] == family[truth])

        comparisons.append(
            {
                "comparison": comparison["comparison"],
                "era": comparison["era"],
                "baseline_version": comparison["baseline_version"],
                "candidate_credit": credit(a),
                "baseline_credit": credit(b),
                "candidate": a,
                "baseline": b,
                "reference": truth,
            }
        )
    return {"compared": comparisons, "missing_labels": missing}


def make_pattern_labels_receipt(request: PatternLabels, output: dict) -> dict:
    if not (
        len(output["compared"]) + len(output["missing_labels"])
        == len(request.eligible_pairs)
    ):
        raise ValueError("pattern_labels 结果无法与业务输入对账")
    return {
        "labeled": len(output["compared"]),
        "missing_catalog_pattern_codes": sorted(
            {c for row in output["missing_labels"] for c in row["unknown"]}
        ),
        "variant_exact_matches": sum(
            row["candidate_credit"] == 2 for row in output["compared"]
        ),
        "variant_family_matches": sum(
            row["candidate_credit"] == 1 for row in output["compared"]
        ),
        "legacy_wrong_matches": sum(
            row["baseline_credit"] == 0 for row in output["compared"]
        ),
        "archived_pattern_families": sorted({r["family"] for r in request.patterns}),
        "confirmed_pair_count": len(output["compared"]),
    }
