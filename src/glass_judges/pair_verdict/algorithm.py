from .contracts import PairVerdict


def calculate(request: PairVerdict) -> dict:
    compared = request.compared
    verdicts = []
    tally = dict(win=0, loss=0, tie=0)
    for row in compared:
        delta = row["candidate_credit"] - row["baseline_credit"]
        result = "win" if delta > 0 else "loss" if delta < 0 else "tie"
        tally[result] += 1
        verdicts.append(
            row
            | {
                "result": result,
                "delta": delta,
                "misidentified": row["candidate"] != row["reference"],
            }
        )
    return {"verdicts": verdicts, "tally": tally}


def make_pair_verdict_receipt(request: PairVerdict, output: dict) -> dict:
    if not (sum(output["tally"].values()) == len(request.compared)):
        raise ValueError("pair_verdict 结果无法与业务输入对账")
    return {
        "advantages": output["tally"]["win"] - output["tally"]["loss"],
        "net_family_credit": sum(row["delta"] for row in output["verdicts"]),
        "decisive_blind_pages": [
            row["comparison"] for row in output["verdicts"] if row["result"] != "tie"
        ],
        "blind_ties": output["tally"]["tie"],
        "missing_exact_pattern_pages": [
            row["comparison"] for row in output["verdicts"] if row["misidentified"]
        ],
        "strongest_delta": max((r["delta"] for r in output["verdicts"]), default=None),
        "weakest_delta": min((r["delta"] for r in output["verdicts"]), default=None),
    }
