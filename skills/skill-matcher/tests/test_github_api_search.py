import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).parents[1] / "scripts" / "github_api_search.py"


def load_module():
    spec = importlib.util.spec_from_file_location("github_api_search", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request_once(self, endpoint, params=None):
        self.calls.append((endpoint, dict(params or {})))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class RoutingTransport:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def request_once(self, endpoint, params=None):
        params = dict(params or {})
        self.calls.append((endpoint, params))
        key = (endpoint, tuple(sorted(params.items())))
        return self.routes[key]


class GitHubApiSearchTests(unittest.TestCase):
    def test_loads_assignment_from_explicit_token_file_without_sourcing_it(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            token_file = Path(tmp) / "github"
            token_file.write_text(
                "# shell syntax must be parsed, never sourced\n"
                + "GITHUB_"
                + "TOKEN=test-token-value\n"
                "MALICIOUS=$(touch should-not-run)\n",
                encoding="utf-8",
            )

            token, source = module.resolve_credential({}, token_file)

            self.assertEqual(token, "test-token-value")
            self.assertEqual(source, f"file:{token_file}")
            self.assertFalse((Path(tmp) / "should-not-run").exists())

    def test_cli_does_not_read_a_token_file_unless_explicitly_requested(self):
        module = load_module()

        args = module._build_parser().parse_args(["auth"])

        self.assertIsNone(args.token_file)

    def test_default_token_file_argument_resolves_to_none(self):
        module = load_module()

        token_file = module.resolve_token_file_argument(None, no_token_file=False)

        self.assertIsNone(token_file)

    def test_prefers_environment_and_falls_back_to_gh_keyring(self):
        module = load_module()

        token, source = module.resolve_credential({"GH_TOKEN": "ghp_env"}, Path("/missing"))
        self.assertEqual((token, source), ("ghp_env", "env:GH_TOKEN"))

        token, source = module.resolve_credential({}, Path("/missing"))
        self.assertEqual((token, source), (None, "gh-keyring"))

    def test_transport_never_places_token_in_command_arguments(self):
        module = load_module()
        captured = {}

        def runner(command, **kwargs):
            captured["command"] = command
            captured["env"] = kwargs["env"]
            return subprocess.CompletedProcess(
                command,
                0,
                stdout="HTTP/2.0 200 OK\ncontent-type: application/json\n\n{}\n",
                stderr="",
            )

        transport = module.GhTransport(token="ghp_secret", runner=runner)
        transport.request_once("/rate_limit")

        self.assertNotIn("ghp_secret", " ".join(captured["command"]))
        self.assertEqual(captured["env"]["GH_TOKEN"], "ghp_secret")

    def test_rate_limit_wait_replays_the_identical_request(self):
        module = load_module()
        waits = []
        transport = FakeTransport(
            [
                module.ApiFailure(403, {"x-ratelimit-reset": "100"}, "rate limit"),
                module.ApiResponse(200, {}, {"ok": True}),
            ]
        )
        client = module.ApiClient(transport, sleeper=waits.append, clock=lambda: 90)

        response = client.request("/search/code", {"q": "video filename:SKILL.md"})

        self.assertEqual(response.data, {"ok": True})
        self.assertEqual(transport.calls[0], transport.calls[1])
        self.assertEqual(waits, [12])

    def test_transient_network_error_uses_backoff_then_retries(self):
        module = load_module()
        waits = []
        transport = FakeTransport(
            [
                module.ApiFailure(None, {}, "EOF"),
                module.ApiResponse(200, {}, {"ok": True}),
            ]
        )
        client = module.ApiClient(transport, sleeper=waits.append, clock=lambda: 0)

        client.request("/search/repositories", {"q": "video skill"})

        self.assertEqual(waits, [2])
        self.assertEqual(transport.calls[0], transport.calls[1])

    def test_search_all_pages_collects_results_and_reports_window_exhaustion(self):
        module = load_module()
        transport = FakeTransport(
            [
                module.ApiResponse(
                    200,
                    {},
                    {"total_count": 1002, "incomplete_results": False, "items": [{"id": 1}, {"id": 2}]},
                ),
                module.ApiResponse(
                    200,
                    {},
                    {"total_count": 1002, "incomplete_results": False, "items": [{"id": 3}]},
                ),
            ]
        )
        client = module.ApiClient(transport, sleeper=lambda _delay: None, clock=lambda: 0)

        result = module.search_all_pages(
            client,
            "/search/repositories",
            "video skill",
            per_page=2,
            window_limit=3,
        )

        self.assertEqual([item["id"] for item in result["items"]], [1, 2, 3])
        self.assertEqual(result["pages"], 2)
        self.assertTrue(result["window_exhausted"])

    def test_compact_code_search_output_drops_large_nested_repository_payload(self):
        module = load_module()
        result = {
            "query": "video filename:SKILL.md",
            "endpoint": "/search/code",
            "total_count": 1,
            "incomplete_results": False,
            "pages": 1,
            "unique_items": 1,
            "window_exhausted": False,
            "items": [
                {
                    "name": "SKILL.md",
                    "path": ".agents/skills/video/SKILL.md",
                    "sha": "abc123",
                    "html_url": "https://github.com/acme/video/blob/main/SKILL.md",
                    "score": 1.0,
                    "repository": {
                        "id": 99,
                        "full_name": "acme/video",
                        "html_url": "https://github.com/acme/video",
                        "owner": {
                            "login": "acme",
                            "avatar_url": "https://avatars.example/acme",
                        },
                        "permissions": {"admin": False, "push": False, "pull": True},
                    },
                }
            ],
        }

        compact = module.compact_search_result(result)

        self.assertEqual(compact["item_format"], "compact")
        self.assertEqual(
            compact["items"],
            [
                {
                    "name": "SKILL.md",
                    "path": ".agents/skills/video/SKILL.md",
                    "sha": "abc123",
                    "html_url": "https://github.com/acme/video/blob/main/SKILL.md",
                    "repository": {
                        "full_name": "acme/video",
                        "html_url": "https://github.com/acme/video",
                    },
                }
            ],
        )

    def test_search_cli_defaults_to_compact_with_explicit_full_opt_in(self):
        module = load_module()

        compact = module._build_parser().parse_args(["repo-search", "video skill"])
        full = module._build_parser().parse_args(
            ["repo-search", "video skill", "--format", "full"]
        )

        self.assertEqual(compact.format, "compact")
        self.assertEqual(full.format, "full")

    def test_main_search_emits_compact_items_by_default(self):
        module = load_module()
        response = module.ApiResponse(
            200,
            {},
            {
                "total_count": 1,
                "incomplete_results": False,
                "items": [
                    {
                        "full_name": "acme/video",
                        "html_url": "https://github.com/acme/video",
                        "description": "Video skill",
                        "owner": {
                            "login": "acme",
                            "type": "Organization",
                            "avatar_url": "https://avatars.example/acme",
                        },
                    }
                ],
            },
        )
        transport = FakeTransport([response])
        module.GhTransport = lambda _token: transport
        stdout = io.StringIO()

        with patch.object(
            sys,
            "argv",
            ["github_api_search.py", "repo-search", "video skill"],
        ), patch.dict(os.environ, {}, clear=True), redirect_stdout(stdout):
            exit_code = module.main()

        payload = json.loads(stdout.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertEqual(payload["item_format"], "compact")
        self.assertNotIn("avatar_url", payload["items"][0]["owner"])
        self.assertEqual(payload["credential_source"], "gh-keyring")

    def test_truncated_tree_falls_back_to_recursive_contents_walk(self):
        module = load_module()
        routes = {
            ("/repos/acme/video", ()): module.ApiResponse(200, {}, {"default_branch": "main"}),
            ("/repos/acme/video/git/trees/main", (("recursive", "1"),)): module.ApiResponse(
                200, {}, {"truncated": True, "tree": []}
            ),
            ("/repos/acme/video/contents", (("ref", "main"),)): module.ApiResponse(
                200,
                {},
                [
                    {"type": "file", "path": "SKILL.md", "size": 10},
                    {"type": "dir", "path": "scripts", "size": 0},
                ],
            ),
            ("/repos/acme/video/contents/scripts", (("ref", "main"),)): module.ApiResponse(
                200, {}, [{"type": "file", "path": "scripts/render.py", "size": 20}]
            ),
        }
        client = module.ApiClient(RoutingTransport(routes), sleeper=lambda _delay: None, clock=lambda: 0)

        result = module.enumerate_repository_tree(client, "acme/video")

        self.assertEqual(result["source"], "contents-fallback")
        self.assertEqual([entry["path"] for entry in result["entries"]], ["SKILL.md", "scripts", "scripts/render.py"])


if __name__ == "__main__":
    unittest.main()
