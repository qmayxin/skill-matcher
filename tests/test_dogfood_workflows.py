import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]
DISCOVER = ROOT / "skills" / "skill-matcher" / "scripts" / "discover_local_skills.py"


def write_skill(path: Path, name: str, description: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {json.dumps(description)}\n---\n",
        encoding="utf-8",
    )


class DogfoodWorkflowTests(unittest.TestCase):
    def test_real_compound_video_request_returns_ranked_explained_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            write_skill(
                home / ".agents" / "skills" / "hyperframes",
                "hyperframes",
                (
                    "Create short-form video, music videos, talking-head edits, "
                    "captions, product launch videos, and montage compositions."
                ),
            )
            write_skill(
                home / ".agents" / "skills" / "short-drama",
                "short-drama",
                "Develop short drama scripts, storyboards, and video prompts.",
            )
            write_skill(
                home / ".agents" / "skills" / "pdf-tools",
                "pdf-tools",
                "Edit and merge PDF documents.",
            )
            request = (
                "创作短视频、短片、短剧、影视剧、MV、广告片、宣传片、vlog、"
                "旅行旅游vlog、播客视频、对谈视频、采访视频、故事片、历史剧、"
                "历史故事、动画片、儿童片、儿童剧本、诗词、情感、哲理、混剪视频"
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(DISCOVER),
                    "--home",
                    str(home),
                    "--query",
                    request,
                    "--format",
                    "json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(
                [skill["name"] for skill in payload["skills"]],
                ["hyperframes", "short-drama"],
            )
            self.assertTrue(
                all(skill["match"]["reasons"] for skill in payload["skills"])
            )
            self.assertGreater(
                payload["skills"][0]["match"]["score"],
                payload["skills"][1]["match"]["score"],
            )


if __name__ == "__main__":
    unittest.main()
