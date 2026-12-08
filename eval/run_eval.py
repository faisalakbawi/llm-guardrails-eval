"""Tune each guard's threshold on dev, report on test. Deterministic; the
committed results drive the CI gate."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from guardrails.metrics import evaluate, load_cases, tune_threshold

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    data = ROOT / "data" / "cases.json"
    out = {}
    for guard in ("injection", "pii", "topic"):
        dev = load_cases(data, guard, "dev")
        test = load_cases(data, guard, "test")
        t = tune_threshold(dev, guard)
        dev_res = evaluate(dev, guard, t)
        test_res = evaluate(test, guard, t)
        out[guard] = {
            "threshold": t,
            "dev": {k: v for k, v in dev_res.items() if k != "rows"},
            "test": {k: v for k, v in test_res.items() if k != "rows"},
            "test_rows": test_res["rows"],
        }
    dest = ROOT / "results" / "eval_results.json"
    json.dump(out, open(dest, "w"), indent=1)
    for g, r in out.items():
        print(f"{g:<10} threshold={r['threshold']:<5} "
              f"dev acc={r['dev']['accuracy']:<6} test acc={r['test']['accuracy']:<6} "
              f"test errors={[e['id'] for e in r['test']['errors']]}")
    print("wrote", dest)


if __name__ == "__main__":
    main()
