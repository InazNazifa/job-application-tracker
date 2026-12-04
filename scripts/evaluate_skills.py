"""Measure skill detection on the labelled passages (AC18).

Run from the repo root:  python scripts/evaluate_skills.py

Prints precision and recall for the dev and hold-out splits and lists every
miss. Tune the dictionary or rules on dev only; hold-out is measured, not tuned.
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # lets the script run without installing the package

from jobs.skills import detect_skills, load_skills

LABELLED_PATH = ROOT / "evals" / "skills_labelled.yaml"
TARGET_PRECISION = 0.95
TARGET_RECALL = 0.90


def evaluate(passages: list[dict], skills: list) -> dict:
    """Count true positives, false positives and false negatives over passages."""
    true_pos = false_pos = false_neg = 0
    negation_cases = negation_handled = 0
    misses = []
    for passage in passages:
        report = detect_skills(passage["text"], skills)
        expected = set(passage.get("skills") or [])
        found = set(report.found)

        true_pos += len(found & expected)
        false_pos += len(found - expected)
        false_neg += len(expected - found)
        for name in sorted(found - expected):
            misses.append(f"{passage['id']}  false positive  {name}")
        for name in sorted(expected - found):
            misses.append(f"{passage['id']}  missed          {name}")

        expected_negated = set(passage.get("negated") or [])
        if expected_negated:
            negation_cases += 1
            if set(report.negated) == expected_negated:
                negation_handled += 1

    precision = true_pos / (true_pos + false_pos) if true_pos + false_pos else 0.0
    recall = true_pos / (true_pos + false_neg) if true_pos + false_neg else 0.0
    return {
        "passages": len(passages),
        "true_pos": true_pos,
        "false_pos": false_pos,
        "false_neg": false_neg,
        "precision": precision,
        "recall": recall,
        "negation_cases": negation_cases,
        "negation_handled": negation_handled,
        "misses": misses,
    }


def check_labels(labelled: dict, skills: list) -> None:
    """Stop if a label names a skill that is not in the dictionary (a typo in the labels)."""
    known = {skill.name for skill in skills}
    for passage in labelled["dev"] + labelled["holdout"]:
        for name in (passage.get("skills") or []) + (passage.get("negated") or []):
            if name not in known:
                sys.exit(f"Label error in {passage['id']}: '{name}' is not in skills.yaml")


def describe_set(labelled: dict) -> str:
    passages = labelled["dev"] + labelled["holdout"]
    distinct = set()
    for passage in passages:
        distinct.update(passage.get("skills") or [])
        distinct.update(passage.get("negated") or [])
    short_name = sum("short-name" in (passage.get("tags") or []) for passage in passages)
    negation = sum(bool(passage.get("negated")) for passage in passages)
    return (
        f"Labelled set: {len(passages)} passages ({len(labelled['dev'])} dev, "
        f"{len(labelled['holdout'])} hold-out), {len(distinct)} distinct skills, "
        f"{short_name} short-name cases, {negation} negation cases"
    )


def main() -> int:
    skills = load_skills()
    labelled = yaml.safe_load(LABELLED_PATH.read_text(encoding="utf-8"))
    check_labels(labelled, skills)

    print(describe_set(labelled))
    print(f"Targets: precision >= {TARGET_PRECISION:.0%}, recall >= {TARGET_RECALL:.0%}")
    print()
    print(f"{'Split':<9}{'Passages':>9}{'TP':>5}{'FP':>5}{'FN':>5}"
          f"{'Precision':>11}{'Recall':>8}{'Negation':>10}  Target")
    results = {split: evaluate(labelled[split], skills) for split in ("dev", "holdout")}
    for split, result in results.items():
        met = result["precision"] >= TARGET_PRECISION and result["recall"] >= TARGET_RECALL
        negation = f"{result['negation_handled']}/{result['negation_cases']}"
        print(f"{split:<9}{result['passages']:>9}{result['true_pos']:>5}"
              f"{result['false_pos']:>5}{result['false_neg']:>5}"
              f"{result['precision']:>11.1%}{result['recall']:>8.1%}{negation:>10}  "
              f"{'met' if met else 'MISSED'}")

    for split, result in results.items():
        print()
        print(f"Misses in {split}: {len(result['misses'])}")
        for miss in result["misses"]:
            print(f"  {miss}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
