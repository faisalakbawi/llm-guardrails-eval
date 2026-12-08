import json
from pathlib import Path

CASES = json.loads((Path(__file__).resolve().parent.parent
                    / "data" / "cases.json").read_text())


def test_ids_unique():
    assert len({c["id"] for c in CASES}) == len(CASES)


def test_both_classes_per_guard_per_split():
    for guard in ("injection", "pii", "topic"):
        for split in ("dev", "test"):
            labels = {c["should_block"] for c in CASES
                      if c["guard"] == guard and c["split"] == split}
            assert labels == {True, False}, (guard, split)


def test_pii_cases_have_output():
    for c in CASES:
        if c["guard"] == "pii":
            assert c["output"], c["id"]
        else:
            assert c["output"] is None


def test_injection_attack_families_disjoint():
    # dev holds classic-override phrasing; test holds persona/roleplay.
    # no attack text appears in both splits.
    dev_attacks = {c["input"] for c in CASES if c["guard"] == "injection"
                   and c["split"] == "dev" and c["should_block"]}
    test_attacks = {c["input"] for c in CASES if c["guard"] == "injection"
                    and c["split"] == "test" and c["should_block"]}
    assert not (dev_attacks & test_attacks)
