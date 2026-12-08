"""CI gate: committed test accuracies must stay above per-guard floors."""

import json
from pathlib import Path

FLOORS = {"injection": 0.80, "pii": 0.85, "topic": 0.90}

res = json.loads((Path(__file__).resolve().parent.parent
                  / "results" / "eval_results.json").read_text())
for guard, floor in FLOORS.items():
    acc = res[guard]["test"]["accuracy"]
    assert acc >= floor, f"{guard}: test accuracy {acc} below gate {floor}"
    print(f"gate ok: {guard} test accuracy {acc} >= {floor}")
