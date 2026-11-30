from .contracts import PairVerdict


def calculate(request: PairVerdict) -> dict:
    compared = request.compared
    verdicts = []
    tallies = {}
    for row in compared:
        delta = row["candidate_credit"] - row["baseline_credit"]
        result = "win" if delta > 0 else "loss" if delta < 0 else "tie"
        ledger = tallies.setdefault(
            row["baseline_version"], dict(win=0, loss=0, tie=0)
        )
        ledger[result] += 1
        verdicts.append(
            row
            | {
                "result": result,
                "delta": delta,
                "misidentified": row["candidate"] != row["reference"],
            }
        )
    tally = [
        {"baseline_version": version} | tallies[version]
        for version in sorted(tallies)
    ]
    return {"verdicts": verdicts, "tally": tally}


def make_pair_verdict_receipt(request: PairVerdict, output: dict) -> dict:
    if not (
        sum(row["win"] + row["loss"] + row["tie"] for row in output["tally"])
        == len(request.compared)
    ):
        raise ValueError("pair_verdict 结果无法与业务输入对账")
    return {
        "advantages_by_version": {
            row["baseline_version"]: row["win"] - row["loss"]
            for row in output["tally"]
        },
        "net_family_credit_by_version": {
            version: sum(
                row["delta"]
                for row in output["verdicts"]
                if row["baseline_version"] == version
            )
            for version in sorted(
                {row["baseline_version"] for row in output["verdicts"]}
            )
        },
        "decisive_blind_pages": [
            row["comparison"] for row in output["verdicts"] if row["result"] != "tie"
        ],
        "blind_ties": sum(row["tie"] for row in output["tally"]),
        "missing_exact_pattern_pages": [
            row["comparison"] for row in output["verdicts"] if row["misidentified"]
        ],
        "strongest_delta": max((r["delta"] for r in output["verdicts"]), default=None),
        "weakest_delta": min((r["delta"] for r in output["verdicts"]), default=None),
    }
