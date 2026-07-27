import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "validate_public_release.py"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_public_release", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PublicReleaseValidatorTests(unittest.TestCase):
    def test_reads_required_skill_frontmatter(self):
        module = load_module()
        text = "---\nname: skill-matcher\ndescription: Find and verify skills.\n---\n"

        fields = module.read_frontmatter(text)

        self.assertEqual(fields["name"], "skill-matcher")
        self.assertEqual(fields["description"], "Find and verify skills.")

    def test_detects_personal_paths_and_token_like_values(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "skill"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: test\ndescription: test\n---\n"
                + "/Users/"
                + "alice/private\n",
                encoding="utf-8",
            )
            (skill / "unsafe.txt").write_text(
                "GITHUB_" + "TOKEN=real-looking-secret",
                encoding="utf-8",
            )

            errors = module.check_sensitive_content(skill)

            self.assertTrue(any("personal absolute path" in error for error in errors))
            self.assertTrue(any("credential assignment" in error for error in errors))

    def test_repository_contract_scans_files_outside_skill_directory(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in module.REQUIRED_REPOSITORY_FILES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("placeholder\n", encoding="utf-8")
            skill = root / "skills" / "skill-matcher"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: skill-matcher\n"
                "description: Use this skill to find skills. 支持查找技能。\n"
                "---\n",
                encoding="utf-8",
            )
            (skill / "LICENSE.txt").write_text("GPL-3.0\n", encoding="utf-8")
            (root / "README.md").write_text(
                "Private source: " + "/Users/" + "alice/project\n",
                encoding="utf-8",
            )

            errors = module.check_repository_contract(root, check_evals=False)

            self.assertTrue(any("personal absolute path" in error for error in errors))

    def test_validates_balanced_bilingual_trigger_queries(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trigger_queries.json"
            cases = []
            for index in range(5):
                cases.append(
                    {
                        "id": f"en-positive-{index}",
                        "language": "en",
                        "query": "Find a skill for video editing",
                        "should_trigger": True,
                    }
                )
                cases.append(
                    {
                        "id": f"zh-positive-{index}",
                        "language": "zh-CN",
                        "query": "帮我寻找视频剪辑技能",
                        "should_trigger": True,
                    }
                )
                cases.append(
                    {
                        "id": f"en-negative-{index}",
                        "language": "en",
                        "query": "Edit this video now",
                        "should_trigger": False,
                    }
                )
                cases.append(
                    {
                        "id": f"zh-negative-{index}",
                        "language": "zh-CN",
                        "query": "直接剪辑这个视频",
                        "should_trigger": False,
                    }
                )
            path.write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")

            errors = module.check_trigger_evals(path)

            self.assertEqual(errors, [])

    def test_repository_contract_accepts_publish_ready_fixture(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in module.REQUIRED_REPOSITORY_FILES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("placeholder\n", encoding="utf-8")
            skill = root / "skills" / "skill-matcher"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: skill-matcher\n"
                "description: Use this skill to find skills. 支持查找技能。\n"
                "---\n",
                encoding="utf-8",
            )
            (skill / "LICENSE.txt").write_text("GPL-3.0\n", encoding="utf-8")

            errors = module.check_repository_contract(root, check_evals=False)

            self.assertEqual(errors, [])

    def test_requires_license_inside_installable_skill(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in module.REQUIRED_REPOSITORY_FILES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("placeholder\n", encoding="utf-8")
            skill = root / "skills" / "skill-matcher"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: skill-matcher\n"
                "description: Use this skill to find skills. 支持查找技能。\n"
                "---\n",
                encoding="utf-8",
            )

            errors = module.check_repository_contract(root, check_evals=False)

            self.assertIn("missing skills/skill-matcher/LICENSE.txt", errors)

    def test_behavior_evals_require_prompt_injection_security_cases(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "behavior_cases.json"
            cases = [
                {
                    "id": f"workflow-{index}",
                    "category": "workflow",
                    "prompt": "Find a skill.",
                    "assertions": ["checks local inventory"],
                }
                for index in range(12)
            ]
            path.write_text(json.dumps(cases), encoding="utf-8")

            errors = module.check_behavior_evals(path)

            self.assertTrue(
                any("at least 2 security cases" in error for error in errors)
            )

    def test_ci_has_one_stable_required_gate_after_the_matrix(self):
        root = Path(__file__).parents[1]
        workflow = (root / ".github" / "workflows" / "ci.yml").read_text(
            encoding="utf-8"
        )

        self.assertIn("  required:\n", workflow)
        self.assertIn("    needs: test\n", workflow)
        self.assertIn("needs.test.result", workflow)
        self.assertIn("actions/setup-python@v7", workflow)


if __name__ == "__main__":
    unittest.main()
