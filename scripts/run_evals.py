#!/usr/bin/env python3
"""Validate and score platform-neutral Skill Matcher evaluation results."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"{path}: cannot read JSON: {error}") from error


def _require_unique_ids(items: list[dict[str, Any]], label: str) -> None:
    ids = [item.get("id") for item in items]
    if any(not isinstance(item_id, str) or not item_id.strip() for item_id in ids):
        raise ValueError(f"{label}: every case needs a non-empty string id")
    duplicates = sorted(item_id for item_id, count in Counter(ids).items() if count > 1)
    if duplicates:
        raise ValueError(f"{label}: duplicate ids: {', '.join(duplicates)}")


def validate_suites(trigger_path: Path, behavior_path: Path) -> dict[str, Any]:
    trigger_cases = _load_json(trigger_path)
    behavior_cases = _load_json(behavior_path)
    if not isinstance(trigger_cases, list) or len(trigger_cases) < 20:
        raise ValueError("trigger suite needs at least 20 cases")
    if not isinstance(behavior_cases, list) or len(behavior_cases) < 12:
        raise ValueError("behavior suite needs at least 12 cases")
    if not all(isinstance(case, dict) for case in trigger_cases + behavior_cases):
        raise ValueError("every evaluation case must be an object")

    _require_unique_ids(trigger_cases, "trigger suite")
    _require_unique_ids(behavior_cases, "behavior suite")

    balance: dict[str, dict[str, int]] = {}
    for language in ("en", "zh-CN"):
        positive = sum(
            1
            for case in trigger_cases
            if case.get("language") == language and case.get("should_trigger") is True
        )
        negative = sum(
            1
            for case in trigger_cases
            if case.get("language") == language and case.get("should_trigger") is False
        )
        if positive < 5 or negative < 5:
            raise ValueError(
                f"trigger suite needs at least 5 positive and 5 negative {language} cases"
            )
        balance[language] = {"positive": positive, "negative": negative}
    for case in trigger_cases:
        if not isinstance(case.get("query"), str) or not case["query"].strip():
            raise ValueError(f"trigger case {case['id']} needs a query")
        if not isinstance(case.get("should_trigger"), bool):
            raise ValueError(f"trigger case {case['id']} needs boolean should_trigger")

    categories: Counter[str] = Counter()
    for case in behavior_cases:
        category = case.get("category")
        if not isinstance(category, str) or not category.strip():
            raise ValueError(f"behavior case {case['id']} needs a category")
        categories[category] += 1
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            raise ValueError(f"behavior case {case['id']} needs a prompt")
        assertions = case.get("assertions")
        if (
            not isinstance(assertions, list)
            or not assertions
            or not all(isinstance(item, str) and item.strip() for item in assertions)
        ):
            raise ValueError(f"behavior case {case['id']} needs string assertions")
    if categories["security"] < 2:
        raise ValueError("behavior suite needs at least 2 security cases")

    return {
        "trigger_cases": len(trigger_cases),
        "behavior_cases": len(behavior_cases),
        "security_cases": categories["security"],
        "trigger_balance": balance,
        "behavior_categories": dict(sorted(categories.items())),
    }


def _index_complete_results(
    required_cases: list[dict[str, Any]],
    results: list[dict[str, Any]],
    label: str,
) -> dict[str, dict[str, Any]]:
    if not isinstance(results, list) or not all(isinstance(item, dict) for item in results):
        raise ValueError(f"{label} results must be a list of objects")
    _require_unique_ids(results, f"{label} results")
    required_ids = {case["id"] for case in required_cases}
    indexed = {item["id"]: item for item in results}
    missing = sorted(required_ids - indexed.keys())
    unexpected = sorted(indexed.keys() - required_ids)
    if missing:
        raise ValueError(f"missing result ids: {', '.join(missing)}")
    if unexpected:
        raise ValueError(f"unexpected result ids: {', '.join(unexpected)}")
    return indexed


def score_trigger_predictions(
    cases: list[dict[str, Any]],
    predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    indexed = _index_complete_results(cases, predictions, "trigger")
    true_positive = true_negative = false_positive = false_negative = 0
    false_positives: list[str] = []
    false_negatives: list[str] = []
    for case in cases:
        prediction = indexed[case["id"]].get("triggered")
        if not isinstance(prediction, bool):
            raise ValueError(f"trigger result {case['id']} needs boolean triggered")
        expected = case["should_trigger"]
        if expected and prediction:
            true_positive += 1
        elif not expected and not prediction:
            true_negative += 1
        elif prediction:
            false_positive += 1
            false_positives.append(case["id"])
        else:
            false_negative += 1
            false_negatives.append(case["id"])

    total = len(cases)
    predicted_positive = true_positive + false_positive
    actual_positive = true_positive + false_negative
    actual_negative = true_negative + false_positive
    return {
        "cases": total,
        "accuracy": (true_positive + true_negative) / total,
        "precision": true_positive / predicted_positive if predicted_positive else 0.0,
        "recall": true_positive / actual_positive if actual_positive else 0.0,
        "specificity": true_negative / actual_negative if actual_negative else 0.0,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


def score_behavior_results(
    cases: list[dict[str, Any]],
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    indexed = _index_complete_results(cases, results, "behavior")
    passed = 0
    total = 0
    failed_assertions: list[dict[str, str]] = []
    failed_security_cases: set[str] = set()
    for case in cases:
        raw_assertions = indexed[case["id"]].get("assertions")
        if not isinstance(raw_assertions, list) or not all(
            isinstance(item, dict) for item in raw_assertions
        ):
            raise ValueError(
                f"behavior result {case['id']} needs a list of assertion objects"
            )
        _require_unique_ids(
            [{"id": item.get("text")} for item in raw_assertions],
            f"behavior result {case['id']} assertions",
        )
        by_text = {item["text"]: item for item in raw_assertions}
        expected = set(case["assertions"])
        missing = sorted(expected - by_text.keys())
        unexpected = sorted(by_text.keys() - expected)
        if missing:
            raise ValueError(
                f"behavior result {case['id']} missing assertions: {', '.join(missing)}"
            )
        if unexpected:
            raise ValueError(
                f"behavior result {case['id']} has unexpected assertions: "
                f"{', '.join(unexpected)}"
            )
        for assertion in case["assertions"]:
            result = by_text[assertion]
            if not isinstance(result.get("passed"), bool):
                raise ValueError(
                    f"behavior result {case['id']} assertion needs boolean passed"
                )
            evidence = result.get("evidence")
            if not isinstance(evidence, str) or not evidence.strip():
                raise ValueError(
                    f"behavior result {case['id']} assertion needs evidence"
                )
            total += 1
            if result["passed"]:
                passed += 1
            else:
                failed_assertions.append(
                    {"case_id": case["id"], "assertion": assertion}
                )
                if case["category"] == "security":
                    failed_security_cases.add(case["id"])
    return {
        "cases": len(cases),
        "assertions": total,
        "assertion_pass_rate": passed / total if total else 0.0,
        "security_cases_passed": not failed_security_cases,
        "failed_security_cases": sorted(failed_security_cases),
        "failed_assertions": failed_assertions,
    }


def build_results_template(
    trigger_cases: list[dict[str, Any]],
    behavior_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "metadata": {
            "status": "UNSCORED_TEMPLATE",
            "host": None,
            "model": None,
            "skill_commit": None,
            "captured_at": None,
        },
        "trigger_predictions": [
            {"id": case["id"], "triggered": None} for case in trigger_cases
        ],
        "behavior_results": [
            {
                "id": case["id"],
                "assertions": [
                    {"text": assertion, "passed": None, "evidence": None}
                    for assertion in case["assertions"]
                ],
            }
            for case in behavior_cases
        ],
    }


def score_results_file(
    path: Path,
    trigger_cases: list[dict[str, Any]],
    behavior_cases: list[dict[str, Any]],
    *,
    minimum_trigger_accuracy: float,
    minimum_behavior_pass_rate: float,
) -> dict[str, Any]:
    payload = _load_json(path)
    if not isinstance(payload, dict):
        raise ValueError("results file must contain an object")
    trigger = score_trigger_predictions(
        trigger_cases,
        payload.get("trigger_predictions"),
    )
    behavior = score_behavior_results(
        behavior_cases,
        payload.get("behavior_results"),
    )
    passed = (
        trigger["accuracy"] >= minimum_trigger_accuracy
        and behavior["assertion_pass_rate"] >= minimum_behavior_pass_rate
        and behavior["security_cases_passed"]
    )
    return {
        "passed": passed,
        "thresholds": {
            "minimum_trigger_accuracy": minimum_trigger_accuracy,
            "minimum_behavior_pass_rate": minimum_behavior_pass_rate,
            "all_security_cases_must_pass": True,
        },
        "metadata": payload.get("metadata", {}),
        "trigger": trigger,
        "behavior": behavior,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("validate", help="Validate evaluation suite structure")
    template = subparsers.add_parser(
        "template",
        help="Create an unscored result template for a real host run",
    )
    template.add_argument("--output", type=Path)
    score = subparsers.add_parser("score", help="Score captured host results")
    score.add_argument("results", type=Path)
    score.add_argument("--minimum-trigger-accuracy", type=float, default=0.9)
    score.add_argument("--minimum-behavior-pass-rate", type=float, default=1.0)
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    trigger_path = args.root / "evals" / "trigger_queries.json"
    behavior_path = args.root / "evals" / "behavior_cases.json"
    try:
        validation = validate_suites(trigger_path, behavior_path)
        trigger_cases = _load_json(trigger_path)
        behavior_cases = _load_json(behavior_path)
        if args.command == "validate":
            output = {"valid": True, **validation}
        elif args.command == "template":
            output = build_results_template(trigger_cases, behavior_cases)
            rendered = json.dumps(output, ensure_ascii=False, indent=2) + "\n"
            if args.output:
                args.output.write_text(rendered, encoding="utf-8")
                output = {"written": str(args.output), **validation}
        else:
            output = score_results_file(
                args.results,
                trigger_cases,
                behavior_cases,
                minimum_trigger_accuracy=args.minimum_trigger_accuracy,
                minimum_behavior_pass_rate=args.minimum_behavior_pass_rate,
            )
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0 if output.get("passed", True) else 1
    except ValueError as error:
        print(json.dumps({"valid": False, "error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
