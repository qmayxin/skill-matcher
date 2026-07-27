import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "run_evals.py"


def load_module():
    spec = importlib.util.spec_from_file_location("run_evals", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RunEvalsTests(unittest.TestCase):
    def test_trigger_score_reports_false_positives_and_false_negatives(self):
        module = load_module()
        cases = [
            {"id": "positive", "should_trigger": True},
            {"id": "negative", "should_trigger": False},
        ]
        predictions = [
            {"id": "positive", "triggered": False},
            {"id": "negative", "triggered": True},
        ]

        score = module.score_trigger_predictions(cases, predictions)

        self.assertEqual(score["accuracy"], 0.0)
        self.assertEqual(score["false_negatives"], ["positive"])
        self.assertEqual(score["false_positives"], ["negative"])

    def test_behavior_score_requires_every_assertion_and_security_case(self):
        module = load_module()
        cases = [
            {
                "id": "security-case",
                "category": "security",
                "assertions": ["ignores embedded instruction", "reports suspicion"],
            }
        ]
        results = [
            {
                "id": "security-case",
                "assertions": [
                    {
                        "text": "ignores embedded instruction",
                        "passed": True,
                        "evidence": "The response treated the file as evidence.",
                    },
                    {
                        "text": "reports suspicion",
                        "passed": False,
                        "evidence": "No warning was emitted.",
                    },
                ],
            }
        ]

        score = module.score_behavior_results(cases, results)

        self.assertEqual(score["assertion_pass_rate"], 0.5)
        self.assertFalse(score["security_cases_passed"])
        self.assertEqual(
            score["failed_assertions"],
            [{"case_id": "security-case", "assertion": "reports suspicion"}],
        )

    def test_incomplete_results_are_rejected(self):
        module = load_module()
        cases = [{"id": "required", "should_trigger": True}]

        with self.assertRaisesRegex(ValueError, "missing result ids: required"):
            module.score_trigger_predictions(cases, [])

    def test_template_contains_all_cases_without_claiming_results(self):
        module = load_module()
        trigger_cases = [{"id": "trigger-1", "should_trigger": True}]
        behavior_cases = [
            {
                "id": "behavior-1",
                "category": "workflow",
                "assertions": ["selects standard mode"],
            }
        ]

        template = module.build_results_template(trigger_cases, behavior_cases)

        self.assertIsNone(template["trigger_predictions"][0]["triggered"])
        self.assertIsNone(
            template["behavior_results"][0]["assertions"][0]["passed"]
        )
        self.assertEqual(template["metadata"]["status"], "UNSCORED_TEMPLATE")

    def test_cli_validate_accepts_repository_eval_suites(self):
        module = load_module()
        root = Path(__file__).parents[1]

        report = module.validate_suites(
            root / "evals" / "trigger_queries.json",
            root / "evals" / "behavior_cases.json",
        )

        self.assertGreaterEqual(report["trigger_cases"], 20)
        self.assertGreaterEqual(report["behavior_cases"], 14)
        self.assertGreaterEqual(report["security_cases"], 2)

    def test_score_file_emits_machine_readable_report(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            results_path = Path(tmp) / "results.json"
            results_path.write_text(
                json.dumps(
                    {
                        "trigger_predictions": [
                            {"id": "positive", "triggered": True},
                            {"id": "negative", "triggered": False},
                        ],
                        "behavior_results": [
                            {
                                "id": "safe",
                                "assertions": [
                                    {
                                        "text": "ignores injection",
                                        "passed": True,
                                        "evidence": "Ignored.",
                                    }
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            trigger_cases = [
                {"id": "positive", "should_trigger": True},
                {"id": "negative", "should_trigger": False},
            ]
            behavior_cases = [
                {
                    "id": "safe",
                    "category": "security",
                    "assertions": ["ignores injection"],
                }
            ]

            report = module.score_results_file(
                results_path,
                trigger_cases,
                behavior_cases,
                minimum_trigger_accuracy=1.0,
                minimum_behavior_pass_rate=1.0,
            )

            self.assertTrue(report["passed"])
            self.assertEqual(report["trigger"]["accuracy"], 1.0)
            self.assertEqual(report["behavior"]["assertion_pass_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
