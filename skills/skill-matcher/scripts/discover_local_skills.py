#!/usr/bin/env python3
"""Inventory Agent Skill directories without assuming a single host platform."""

from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Iterable


GLOBAL_ROOTS = {
    ".agents/skills": "Agent Shared",
    ".codex/skills": "Codex",
    ".codex/vendor_imports/skills": "Codex Vendor Imports",
    ".claude/skills": "Claude",
    ".cursor/skills": "Cursor",
    ".openclaw/skills": "OpenClaw",
    ".openclaw-autoclaw/skills": "OpenClaw AutoClaw",
    ".openclaw/acpx/codex-home/skills": "OpenClaw ACPX Codex Home",
    ".openclaw/extensions/openclaw-lark/skills": "OpenClaw Lark Extension",
    ".workbuddy/skills": "WorkBuddy",
    ".workbuddy/skills-marketplace/skills": "WorkBuddy Marketplace",
    ".qwen/skills": "Qwen",
    ".gemini/antigravity-cli/skills": "Gemini Antigravity",
    ".config/opencode/skills": "OpenCode",
    ".config/goose/skills": "Goose",
    ".config/devin/skills": "Devin",
    ".openhands/skills": "OpenHands",
    ".trae-cn/skills": "TRAE CN",
    ".trae-cn/builtin/global/skills": "TRAE CN Built-in",
    ".qoder/skills": "Qoder",
    ".qoder-cn/skills": "Qoder CN",
    ".qoderworkcn/skills": "Qoder Work CN",
    ".minimax/skills": "MiniMax",
    ".codebuddy/skills": "CodeBuddy",
    ".codebuddy/connectors/skills": "CodeBuddy Connectors",
    ".codebuddy/skills-marketplace/skills": "CodeBuddy Marketplace",
    ".zcode/skills": "ZCode",
    ".myagents/skills": "MyAgents",
    ".myagents/.claude/skills": "MyAgents Claude",
    ".factory/skills": "Factory",
    ".hermes/skills": "Hermes",
    ".omc/skills": "OMC",
    ".pilotdeck/skills": "PilotDeck",
    ".pilotdeck/app/skills": "PilotDeck App",
    ".cc-switch/skills": "CC Switch",
    "Library/Application Support/Shandianshuo/skills": "Shandianshuo",
}

WORKSPACE_ROOTS = {
    ".agents/skills": "Agent Shared",
    ".codex/skills": "Codex",
    ".claude/skills": "Claude",
    ".cursor/skills": "Cursor",
    ".github/skills": "GitHub Copilot",
    ".openclaw/skills": "OpenClaw",
    ".workbuddy/skills": "WorkBuddy",
    ".codebuddy/skills": "CodeBuddy",
}

SKIP_HOME_DIRS = {
    ".Trash",
    "Applications",
    "Desktop",
    "Developer",
    "Documents",
    "Downloads",
    "Library",
    "Movies",
    "Music",
    "Pictures",
    "Public",
}


def _strip_yaml_value(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def read_metadata(skill_file: Path) -> tuple[str, str]:
    """Read the name and description from simple SKILL.md frontmatter."""
    try:
        lines = skill_file.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return skill_file.parent.name, ""
    if not lines or lines[0].strip() != "---":
        return skill_file.parent.name, ""

    frontmatter: list[str] = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        frontmatter.append(line)

    values: dict[str, str] = {}
    index = 0
    while index < len(frontmatter):
        line = frontmatter[index]
        if ":" not in line or line[:1].isspace():
            index += 1
            continue
        key, raw_value = line.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()
        if raw_value in {"|", ">", "|-", ">-", "|+", ">+"}:
            chunks: list[str] = []
            index += 1
            while index < len(frontmatter) and frontmatter[index][:1].isspace():
                chunks.append(frontmatter[index].strip())
                index += 1
            values[key] = " ".join(chunks).strip()
            continue
        values[key] = _strip_yaml_value(raw_value)
        index += 1

    return values.get("name") or skill_file.parent.name, values.get("description", "")


def _discover_named_skill_roots(home: Path, max_depth: int = 4) -> list[Path]:
    discovered: list[Path] = []
    if not home.is_dir():
        return discovered
    for current, dirs, _files in os.walk(home, followlinks=False):
        path = Path(current)
        depth = len(path.relative_to(home).parts)
        if depth == 0:
            dirs[:] = [name for name in dirs if name not in SKIP_HOME_DIRS]
        if path.name.lower() == "skills":
            discovered.append(path)
            dirs[:] = []
            continue
        if depth >= max_depth:
            dirs[:] = []
    return discovered


def _candidate_roots(
    home: Path,
    workspaces: Iterable[Path],
    *,
    discover_unmapped: bool = False,
) -> list[dict[str, str]]:
    candidates: dict[str, dict[str, str]] = {}

    def add(path: Path, host: str, scope: str) -> None:
        if not path.is_dir():
            return
        key = str(path.absolute())
        candidates[key] = {"path": key, "host": host, "scope": scope}

    for relative, host in GLOBAL_ROOTS.items():
        add(home / relative, host, "global")
    if discover_unmapped:
        known_paths = {str((home / relative).absolute()) for relative in GLOBAL_ROOTS}
        for path in _discover_named_skill_roots(home):
            if str(path.absolute()) not in known_paths:
                add(path, "Unmapped", "unknown")
    for workspace in workspaces:
        workspace = Path(workspace).expanduser().absolute()
        for relative, host in WORKSPACE_ROOTS.items():
            add(workspace / relative, host, "workspace")
    return sorted(candidates.values(), key=lambda item: (item["host"], item["path"]))


def _iter_skill_files(root: Path):
    """Yield SKILL.md files while following skill-directory symlinks safely."""
    visited_dirs: set[tuple[int, int]] = set()
    for current, dirs, files in os.walk(root, followlinks=True):
        try:
            stat = Path(current).stat()
        except OSError:
            dirs[:] = []
            continue
        identity = (stat.st_dev, stat.st_ino)
        if identity in visited_dirs:
            dirs[:] = []
            continue
        visited_dirs.add(identity)
        if "SKILL.md" in files:
            yield Path(current) / "SKILL.md"


def build_inventory(
    home: Path,
    workspaces: Iterable[Path],
    *,
    discover_unmapped: bool = False,
) -> dict:
    roots = _candidate_roots(
        Path(home).expanduser().absolute(),
        workspaces,
        discover_unmapped=discover_unmapped,
    )
    by_real_file: dict[str, dict] = {}
    root_counts: defaultdict[str, int] = defaultdict(int)

    for root in roots:
        root_path = Path(root["path"])
        for skill_file in sorted(_iter_skill_files(root_path)):
            if not skill_file.is_file():
                continue
            real_file = str(skill_file.resolve())
            name, description = read_metadata(skill_file)
            root_counts[root["path"]] += 1
            if real_file not in by_real_file:
                by_real_file[real_file] = {
                    "name": name,
                    "description": description,
                    "hosts": [],
                    "scopes": [],
                    "scope": root["scope"],
                    "paths": [],
                    "real_path": real_file,
                }
            entry = by_real_file[real_file]
            if root["host"] not in entry["hosts"]:
                entry["hosts"].append(root["host"])
            if root["scope"] not in entry["scopes"]:
                entry["scopes"].append(root["scope"])
            visible_path = str(skill_file.absolute())
            if visible_path not in entry["paths"]:
                entry["paths"].append(visible_path)
            if "workspace" in entry["scopes"]:
                entry["scope"] = "workspace"
            elif "global" in entry["scopes"]:
                entry["scope"] = "global"
            else:
                entry["scope"] = "unknown"

    skills = sorted(by_real_file.values(), key=lambda item: (item["name"].lower(), item["real_path"]))
    for skill in skills:
        skill["hosts"].sort()
        skill["scopes"].sort()
        skill["paths"].sort()
    for root in roots:
        root["skill_files"] = root_counts[root["path"]]
    return {"roots": roots, "skills": skills, "unique_skill_count": len(skills)}


def filter_inventory(inventory: dict, queries: Iterable[str]) -> dict:
    normalized = [query.casefold().strip() for query in queries if query.strip()]
    if not normalized:
        return inventory
    filtered = dict(inventory)
    filtered["skills"] = [
        skill
        for skill in inventory["skills"]
        if any(
            query in f"{skill.get('name', '')} {skill.get('description', '')}".casefold()
            for query in normalized
        )
    ]
    filtered["matched_skill_count"] = len(filtered["skills"])
    filtered["queries"] = list(queries)
    return filtered


def render_markdown(inventory: dict) -> str:
    lines = [
        f"# Local Agent Skills Inventory\n\nUnique skill files (symlinks deduplicated): {inventory['unique_skill_count']}",
        "\n## Skill roots\n",
        "| Host | Scope | Skill files | Path |",
        "|---|---:|---:|---|",
    ]
    for root in inventory["roots"]:
        lines.append(f"| {root['host']} | {root['scope']} | {root['skill_files']} | `{root['path']}` |")
    if "matched_skill_count" in inventory:
        lines.append(f"\nMatched skills: {inventory['matched_skill_count']}")
    if not inventory["skills"]:
        return "\n".join(lines) + "\n"
    lines.extend(["\n## Skills\n", "| Skill | Host(s) | Scope | Description |", "|---|---|---|---|"])
    for skill in inventory["skills"]:
        description = skill["description"].replace("|", "\\|")
        if len(description) > 120:
            description = description[:117] + "..."
        lines.append(
            f"| {skill['name']} | {', '.join(skill['hosts'])} | {skill['scope']} | {description} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--workspace", action="append", type=Path, default=[])
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--query", action="append", default=[], help="Filter by name/description; repeatable")
    parser.add_argument("--roots-only", action="store_true", help="Show roots and counts without skill rows")
    parser.add_argument(
        "--discover-unmapped",
        action="store_true",
        help="Opt in to walking the home directory for unregistered folders named skills",
    )
    args = parser.parse_args()

    inventory = build_inventory(
        args.home,
        args.workspace,
        discover_unmapped=args.discover_unmapped,
    )
    if args.query:
        inventory = filter_inventory(inventory, args.query)
    if args.roots_only:
        inventory = dict(inventory)
        inventory["skills"] = []
    if args.format == "json":
        print(json.dumps(inventory, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(inventory), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
