import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "discover_local_skills.py"


def load_module():
    spec = importlib.util.spec_from_file_location("discover_local_skills", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_skill(path: Path, name: str, description: str = "Test skill") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    skill_file = path / "SKILL.md"
    skill_file.write_text(
        f'---\nname: {name}\ndescription: "{description}"\n---\n\n# {name}\n',
        encoding="utf-8",
    )
    return skill_file


class DiscoverLocalSkillsTests(unittest.TestCase):
    def test_maps_known_global_host_and_reads_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            write_skill(home / ".codex" / "skills" / "matcher", "matcher", "Finds skills")

            inventory = load_module().build_inventory(home=home, workspaces=[])

            self.assertEqual(inventory["skills"][0]["name"], "matcher")
            self.assertEqual(inventory["skills"][0]["description"], "Finds skills")
            self.assertEqual(inventory["skills"][0]["hosts"], ["Codex"])

    def test_deduplicates_symlinked_skill_and_keeps_all_hosts(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            source = write_skill(home / ".agents" / "skills" / "shared", "shared")
            claude_dir = home / ".claude" / "skills" / "shared"
            claude_dir.parent.mkdir(parents=True)
            claude_dir.symlink_to(source.parent, target_is_directory=True)

            inventory = load_module().build_inventory(home=home, workspaces=[])

            self.assertEqual(len(inventory["skills"]), 1)
            self.assertEqual(inventory["skills"][0]["hosts"], ["Agent Shared", "Claude"])

    def test_does_not_walk_home_for_unmapped_roots_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            write_skill(home / ".mystery-agent" / "skills" / "custom", "custom")

            inventory = load_module().build_inventory(home=home, workspaces=[])

            self.assertEqual(inventory["skills"], [])
            self.assertEqual(inventory["roots"], [])

    def test_labels_opt_in_unmapped_skill_root_without_guessing_platform(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            write_skill(home / ".mystery-agent" / "skills" / "custom", "custom")

            inventory = load_module().build_inventory(
                home=home,
                workspaces=[],
                discover_unmapped=True,
            )

            self.assertEqual(inventory["skills"][0]["hosts"], ["Unmapped"])
            self.assertEqual(inventory["skills"][0]["scope"], "unknown")
            discovered_root = Path(inventory["roots"][0]["path"])
            self.assertEqual(discovered_root.name, "skills")
            self.assertEqual(discovered_root.parent.name, ".mystery-agent")

    def test_maps_workspace_github_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            workspace = Path(tmp) / "project"
            write_skill(workspace / ".github" / "skills" / "review", "review")

            inventory = load_module().build_inventory(home=home, workspaces=[workspace])

            self.assertEqual(inventory["skills"][0]["hosts"], ["GitHub Copilot"])
            self.assertEqual(inventory["skills"][0]["scope"], "workspace")

    def test_reads_folded_description_with_yaml_chomping_indicator(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            skill_dir = home / ".codex" / "skills" / "folded"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: folded\ndescription: >-\n  First line.\n  Second line.\n---\n",
                encoding="utf-8",
            )

            inventory = load_module().build_inventory(home=home, workspaces=[])

            self.assertEqual(inventory["skills"][0]["description"], "First line. Second line.")

    def test_filters_inventory_by_name_or_description(self):
        inventory = {
            "roots": [],
            "unique_skill_count": 2,
            "skills": [
                {"name": "social-content", "description": "Plan posts and calendars"},
                {"name": "pdf-tools", "description": "Edit documents"},
            ],
        }

        filtered = load_module().filter_inventory(inventory, ["calendar", "不存在"])

        self.assertEqual([skill["name"] for skill in filtered["skills"]], ["social-content"])
        self.assertEqual(filtered["unique_skill_count"], 2)
        self.assertEqual(filtered["matched_skill_count"], 1)

    def test_maps_openclaw_autoclaw_global_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            write_skill(home / ".openclaw-autoclaw" / "skills" / "scheduler", "scheduler")

            inventory = load_module().build_inventory(home=home, workspaces=[])

            self.assertEqual(inventory["skills"][0]["hosts"], ["OpenClaw AutoClaw"])
            self.assertEqual(inventory["skills"][0]["scope"], "global")


if __name__ == "__main__":
    unittest.main()
