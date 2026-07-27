#!/usr/bin/env python3
"""Authenticated GitHub discovery with safe credentials, retries, and pagination."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import deque
from pathlib import Path
from typing import Callable, Iterable
from urllib.parse import quote


SEARCH_WINDOW_LIMIT = 1000
TRANSIENT_DELAYS = (2, 5, 10)


class ApiResponse:
    def __init__(self, status: int, headers: dict[str, str], data):
        self.status = status
        self.headers = {key.lower(): value for key, value in headers.items()}
        self.data = data


class ApiFailure(Exception):
    def __init__(self, status: int | None, headers: dict[str, str], message: str):
        super().__init__(message)
        self.status = status
        self.headers = {key.lower(): value for key, value in headers.items()}
        self.message = message


def _unquote_shell_value(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def _read_token_file(path: Path) -> str | None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return None

    assignment = re.compile(r"^(?:export\s+)?(?:GH_TOKEN|GITHUB_TOKEN)\s*=\s*(.+)$")
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = assignment.match(stripped)
        if match:
            return _unquote_shell_value(match.group(1)) or None
        if stripped.startswith(("ghp_", "github_pat_", "gho_", "ghu_", "ghs_")):
            return stripped
    return None


def resolve_credential(
    environ: dict[str, str] | os._Environ[str] | None = None,
    token_file: Path | None = None,
) -> tuple[str | None, str]:
    """Return a token and sanitized source label without invoking shell code."""
    environ = os.environ if environ is None else environ
    if environ.get("GH_TOKEN"):
        return environ["GH_TOKEN"], "env:GH_TOKEN"
    if environ.get("GITHUB_TOKEN"):
        return environ["GITHUB_TOKEN"], "env:GITHUB_TOKEN"
    if token_file is not None:
        token = _read_token_file(Path(token_file).expanduser())
        if token:
            return token, f"file:{Path(token_file).expanduser()}"
    return None, "gh-keyring"


def token_file_permission_warning(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    try:
        mode = path.stat().st_mode & 0o777
    except OSError:
        return None
    if mode & 0o077:
        return f"token file permissions are {mode:03o}; prefer 600"
    return None


def resolve_token_file_argument(
    token_file: Path | None,
    *,
    no_token_file: bool,
) -> Path | None:
    """Normalize the optional token-file argument without assuming it exists."""
    if no_token_file or token_file is None:
        return None
    return token_file.expanduser()


def _parse_included_output(output: str) -> tuple[int | None, dict[str, str], str]:
    normalized = output.replace("\r\n", "\n")
    separator = normalized.find("\n\n")
    if separator < 0:
        return None, {}, normalized
    header_text = normalized[:separator]
    body = normalized[separator + 2 :]
    header_lines = header_text.splitlines()
    status = None
    if header_lines:
        match = re.match(r"^HTTP/\S+\s+(\d{3})", header_lines[0])
        if match:
            status = int(match.group(1))
    headers: dict[str, str] = {}
    for line in header_lines[1:]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        headers[key.strip().lower()] = value.strip()
    return status, headers, body


class GhTransport:
    """Use `gh api` so an existing GitHub CLI keyring login remains usable."""

    def __init__(
        self,
        token: str | None,
        runner: Callable = subprocess.run,
        base_environ: dict[str, str] | None = None,
    ):
        self.token = token
        self.runner = runner
        self.base_environ = dict(os.environ if base_environ is None else base_environ)

    def request_once(self, endpoint: str, params: dict | None = None) -> ApiResponse:
        command = ["gh", "api", "--include", "--method", "GET", endpoint]
        for key, value in (params or {}).items():
            command.extend(["-f", f"{key}={value}"])
        environment = dict(self.base_environ)
        if self.token:
            environment["GH_TOKEN"] = self.token
        result = self.runner(
            command,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        status, headers, body = _parse_included_output(result.stdout)
        if result.returncode != 0:
            if status is None:
                match = re.search(r"HTTP\s+(\d{3})", result.stderr)
                if match:
                    status = int(match.group(1))
            message = result.stderr.strip() or body.strip() or "gh api request failed"
            if self.token:
                message = message.replace(self.token, "<redacted>")
            raise ApiFailure(status, headers, message)
        try:
            data = json.loads(body) if body.strip() else None
        except json.JSONDecodeError as error:
            raise ApiFailure(status, headers, f"invalid JSON response: {error}") from error
        return ApiResponse(status or 200, headers, data)


class ApiClient:
    def __init__(
        self,
        transport,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ):
        self.transport = transport
        self.sleeper = sleeper
        self.clock = clock

    def _retry_delay(self, failure: ApiFailure, retry_index: int) -> float | None:
        message = failure.message.casefold()
        is_rate_limit = failure.status == 429 or (
            failure.status == 403
            and (
                failure.headers.get("x-ratelimit-remaining") == "0"
                or "rate limit" in message
                or "secondary rate" in message
            )
        )
        if is_rate_limit:
            retry_after = failure.headers.get("retry-after")
            if retry_after:
                try:
                    return max(0.0, float(retry_after))
                except ValueError:
                    pass
            reset = failure.headers.get("x-ratelimit-reset")
            if reset:
                try:
                    return max(0.0, float(reset) - self.clock() + 2)
                except ValueError:
                    pass
            return TRANSIENT_DELAYS[min(retry_index, len(TRANSIENT_DELAYS) - 1)]
        if failure.status is None or failure.status >= 500:
            return TRANSIENT_DELAYS[min(retry_index, len(TRANSIENT_DELAYS) - 1)]
        return None

    def request(self, endpoint: str, params: dict | None = None) -> ApiResponse:
        original_params = dict(params or {})
        for attempt in range(len(TRANSIENT_DELAYS) + 1):
            try:
                return self.transport.request_once(endpoint, original_params)
            except ApiFailure as failure:
                if failure.status in {401, 422}:
                    raise
                delay = self._retry_delay(failure, attempt)
                if delay is None or attempt >= len(TRANSIENT_DELAYS):
                    raise
                self.sleeper(delay)
        raise RuntimeError("unreachable")


def _item_key(item: dict) -> str:
    for field in ("id", "html_url", "url", "full_name", "path"):
        if field in item:
            return f"{field}:{item[field]}"
    return json.dumps(item, ensure_ascii=False, sort_keys=True)


def search_all_pages(
    client: ApiClient,
    endpoint: str,
    query: str,
    *,
    per_page: int = 100,
    window_limit: int = SEARCH_WINDOW_LIMIT,
    extra_params: dict | None = None,
) -> dict:
    per_page = max(1, min(100, per_page))
    window_limit = max(1, min(SEARCH_WINDOW_LIMIT, window_limit))
    items: list[dict] = []
    seen: set[str] = set()
    total_count = 0
    incomplete = False
    page = 1
    pages = 0
    while len(items) < window_limit:
        params = {"q": query, "per_page": per_page, "page": page}
        params.update(extra_params or {})
        data = client.request(endpoint, params).data
        if not isinstance(data, dict):
            raise ApiFailure(None, {}, "search response is not an object")
        batch = data.get("items") or []
        total_count = int(data.get("total_count") or 0)
        incomplete = incomplete or bool(data.get("incomplete_results"))
        pages += 1
        for item in batch:
            key = _item_key(item)
            if key not in seen:
                seen.add(key)
                items.append(item)
                if len(items) >= window_limit:
                    break
        if not batch or len(batch) < per_page or len(items) >= total_count:
            break
        page += 1
    return {
        "query": query,
        "endpoint": endpoint,
        "total_count": total_count,
        "incomplete_results": incomplete,
        "pages": pages,
        "unique_items": len(items),
        "window_exhausted": total_count > len(items) and len(items) >= window_limit,
        "items": items,
    }


def _present_fields(item: dict, fields: Iterable[str]) -> dict:
    return {field: item[field] for field in fields if field in item}


def _compact_repository_item(item: dict) -> dict:
    compact = _present_fields(
        item,
        (
            "full_name",
            "html_url",
            "description",
            "fork",
            "archived",
            "stargazers_count",
            "default_branch",
            "pushed_at",
        ),
    )
    license_data = item.get("license")
    if isinstance(license_data, dict):
        compact["license"] = _present_fields(license_data, ("spdx_id", "name"))
    owner = item.get("owner")
    if isinstance(owner, dict):
        compact["owner"] = _present_fields(owner, ("login", "type"))
    return compact


def _compact_code_item(item: dict) -> dict:
    compact = _present_fields(item, ("name", "path", "sha", "html_url"))
    repository = item.get("repository")
    if isinstance(repository, dict):
        compact["repository"] = _present_fields(repository, ("full_name", "html_url"))
    return compact


def compact_search_result(result: dict) -> dict:
    """Keep search coverage metadata while removing redundant nested API objects."""
    compact = dict(result)
    endpoint = result.get("endpoint")
    item_compactor = (
        _compact_repository_item
        if endpoint == "/search/repositories"
        else _compact_code_item
    )
    compact["items"] = [
        item_compactor(item)
        for item in result.get("items", [])
        if isinstance(item, dict)
    ]
    compact["item_format"] = "compact"
    return compact


def _walk_contents(client: ApiClient, repository: str, branch: str) -> list[dict]:
    pending = deque([""])
    entries: list[dict] = []
    while pending:
        path = pending.popleft()
        suffix = f"/{quote(path, safe='/')}" if path else ""
        response = client.request(f"/repos/{repository}/contents{suffix}", {"ref": branch}).data
        batch: Iterable[dict] = response if isinstance(response, list) else [response]
        for item in batch:
            if not isinstance(item, dict):
                continue
            entry = {
                "path": item.get("path", path),
                "type": item.get("type", "unknown"),
                "size": item.get("size"),
            }
            entries.append(entry)
            if item.get("type") == "dir" and item.get("path"):
                pending.append(item["path"])
    return entries


def enumerate_repository_tree(client: ApiClient, repository: str) -> dict:
    if repository.count("/") != 1:
        raise ValueError("repository must be OWNER/REPO")
    metadata = client.request(f"/repos/{repository}").data
    branch = metadata.get("default_branch") if isinstance(metadata, dict) else None
    if not branch:
        raise ApiFailure(None, {}, "repository metadata has no default_branch")
    branch_path = quote(str(branch), safe="")
    tree_data = client.request(
        f"/repos/{repository}/git/trees/{branch_path}", {"recursive": "1"}
    ).data
    if not isinstance(tree_data, dict):
        raise ApiFailure(None, {}, "tree response is not an object")
    if tree_data.get("truncated"):
        entries = _walk_contents(client, repository, str(branch))
        source = "contents-fallback"
    else:
        entries = [
            {"path": item.get("path"), "type": item.get("type"), "size": item.get("size")}
            for item in tree_data.get("tree", [])
            if isinstance(item, dict)
        ]
        source = "recursive-tree"
    return {
        "repository": repository,
        "default_branch": branch,
        "source": source,
        "entries": entries,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--token-file",
        type=Path,
        default=None,
        help="Explicit credential file parsed without sourcing; no file is read by default",
    )
    parser.add_argument(
        "--no-token-file",
        action="store_true",
        help="Use environment credentials or the GitHub CLI keyring only",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("auth", help="Verify authentication and print sanitized rate limits")

    for name in ("repo-search", "code-search"):
        search = subparsers.add_parser(name)
        search.add_argument("query")
        search.add_argument("--per-page", type=int, default=100)
        search.add_argument("--window-limit", type=int, default=SEARCH_WINDOW_LIMIT)
        search.add_argument(
            "--format",
            choices=("compact", "full"),
            default="compact",
            help="Compact evidence fields by default; full preserves raw GitHub items",
        )

    tree = subparsers.add_parser("tree")
    tree.add_argument("repository", help="OWNER/REPO")
    return parser


def _sanitized_rate_limits(data) -> dict:
    resources = data.get("resources", {}) if isinstance(data, dict) else {}
    return {
        key: resources.get(key)
        for key in ("core", "search", "code_search", "graphql")
        if key in resources
    }


def main() -> int:
    args = _build_parser().parse_args()
    token_file = resolve_token_file_argument(
        args.token_file,
        no_token_file=args.no_token_file,
    )
    token, credential_source = resolve_credential(os.environ, token_file)
    warning = token_file_permission_warning(token_file)
    client = ApiClient(GhTransport(token))
    try:
        if args.command == "auth":
            user = client.request("/user").data
            rate = client.request("/rate_limit").data
            output = {
                "authenticated": True,
                "credential_source": credential_source,
                "login": user.get("login") if isinstance(user, dict) else None,
                "account_type": user.get("type") if isinstance(user, dict) else None,
                "rate_limits": _sanitized_rate_limits(rate),
            }
        elif args.command in {"repo-search", "code-search"}:
            endpoint = "/search/repositories" if args.command == "repo-search" else "/search/code"
            output = search_all_pages(
                client,
                endpoint,
                args.query,
                per_page=args.per_page,
                window_limit=args.window_limit,
            )
            if args.format == "compact":
                output = compact_search_result(output)
            else:
                output["item_format"] = "full"
            output["credential_source"] = credential_source
        else:
            output = enumerate_repository_tree(client, args.repository)
            output["credential_source"] = credential_source
        if warning:
            output["credential_warning"] = warning
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    except (ApiFailure, ValueError) as error:
        status = error.status if isinstance(error, ApiFailure) else None
        message = error.message if isinstance(error, ApiFailure) else str(error)
        if token:
            message = message.replace(token, "<redacted>")
        print(json.dumps({"ok": False, "status": status, "error": message}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
