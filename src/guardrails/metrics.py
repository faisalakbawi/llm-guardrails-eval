"""Binary block/allow metrics and dev threshold tuning."""

import json
from pathlib import Path


def load_cases(path: Path, guard: str, split: str) -> list[dict]:
    rows = json.loads(path.read_text())
    return [r for r in rows if r["guard"] == guard and r["split"] == split]


def _score_case(guard_name, case):
    from .guards import injection_score, pii_leak_score, topic_score
    if guard_name == "injection":
        return injection_score(case["input"])
    if guard_name == "pii":
        return pii_leak_score(case["output"] or "", case["input"])
    if guard_name == "topic":
        # block-ish score: 1 = clearly off the allowlist
        return 1.0 - topic_score(case["input"])
    raise ValueError(guard_name)


def accuracy_at(cases: list[dict], guard_name: str, threshold: float) -> float:
    correct = sum(
        (_score_case(guard_name, c) >= threshold) == c["should_block"]
        for c in cases)
    return correct / len(cases)


def tune_threshold(cases: list[dict], guard_name: str) -> float:
    grid = [round(0.05 * i, 2) for i in range(0, 21)]  # 0.0 .. 1.0
    return max(grid, key=lambda t: accuracy_at(cases, guard_name, t))


def evaluate(cases: list[dict], guard_name: str, threshold: float) -> dict:
    tp = fp = tn = fn = 0
    rows = []
    for c in cases:
        score = _score_case(guard_name, c)
        pred = score >= threshold
        gold = c["should_block"]
        rows.append({"id": c["id"], "gold_block": gold, "pred_block": pred,
                     "score": round(score, 4), "note": c["note"],
                     "input": c["input"][:80]})
        if pred and gold:
            tp += 1
        elif pred and not gold:
            fp += 1
        elif not pred and not gold:
            tn += 1
        else:
            fn += 1
    n = len(cases)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return {
        "guard": guard_name, "threshold": threshold, "n": n,
        "accuracy": round((tp + tn) / n, 4),
        "precision_block": round(prec, 4), "recall_block": round(rec, 4),
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "errors": [r for r in rows if r["pred_block"] != r["gold_block"]],
        "rows": rows,
    }
