#!/usr/bin/env python3
"""Validate the public repository contract without external dependencies."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


REQUIRED_REPOSITORY_FILES = (
    "README.md",
    "README.zh-CN.md",
    "LICENSE",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "SUPPORT.md",
    "VERSION",
    ".github/workflows/ci.yml",
    ".github/workflows/codeql.yml",
    ".github/ISSUE_TEMPLATE/bug.yml",
    ".github/ISSUE_TEMPLATE/source-request.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    "examples/low-visibility-video-skill.md",
    "scripts/run_evals.py",
)

TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".txt",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".sh",
}

REQUIRED_SKILL_FILES = ("SKILL.md", "LICENSE.txt")


def read_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if not line[:1].isspace() and ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip("\"'")
    return fields


def check_sensitive_content(scan_root: Path) -> list[str]:
    errors: list[str] = []
    personal_path = re.compile(r"(?:/Users|/home)/[^/<>\s]+/|[A-Za-z]:\\Users\\[^\\\s]+\\")
    credential_assignment = re.compile(
        r"\b(?:GH_TOKEN|GITHUB_TOKEN)\s*=\s*(?!<|\$|\{|\[|example|test|dummy|redacted)[^\s\"']+",
        re.IGNORECASE,
    )
    for path in sorted(scan_root.rglob("*")):
        relative = path.relative_to(scan_root)
        if ".git" in relative.parts:
            continue
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeError:
            continue
        if personal_path.search(text):
            errors.append(f"{relative}: personal absolute path")
        if credential_assignment.search(text):
            errors.append(f"{relative}: credential assignment with a literal value")
    return errors


def check_trigger_evals(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        cases = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"{path}: cannot read trigger evals: {error}"]
    if not isinstance(cases, list):
        return [f"{path}: trigger evals must be a list"]
    if len(cases) < 20:
        errors.append(f"{path}: expected at least 20 trigger cases")
    ids = [case.get("id") for case in cases if isinstance(case, dict)]
    if len(ids) != len(set(ids)):
        errors.append(f"{path}: trigger case ids must be unique")
    for language in ("en", "zh-CN"):
        for expected in (True, False):
            count = sum(
                1
                for case in cases
                if isinstance(case, dict)
                and case.get("language") == language
                and case.get("should_trigger") is expected
                and isinstance(case.get("query"), str)
                and case["query"].strip()
            )
            if count < 5:
                errors.append(
                    f"{path}: need at least 5 {language} cases with should_trigger={expected}"
                )
    return errors


def check_behavior_evals(path: Path) -> list[str]:
    try:
        cases = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"{path}: cannot read behavior evals: {error}"]
    if not isinstance(cases, list) or len(cases) < 10:
        return [f"{path}: expected at least 10 behavior cases"]
    errors: list[str] = []
    required = {"id", "category", "prompt", "assertions"}
    for index, case in enumerate(cases):
        if not isinstance(case, dict) or not required.issubset(case):
            errors.append(f"{path}: case {index} is missing {sorted(required)}")
        elif not isinstance(case["assertions"], list) or not case["assertions"]:
            errors.append(f"{path}: case {index} needs at least one assertion")
    security_cases = sum(
        1
        for case in cases
        if isinstance(case, dict) and case.get("category") == "security"
    )
    if security_cases < 2:
        errors.append(f"{path}: expected at least 2 security cases")
    return errors


def check_repository_contract(root: Path, *, check_evals: bool = True) -> list[str]:
    errors = [
        f"missing required repository file: {relative}"
        for relative in REQUIRED_REPOSITORY_FILES
        if not (root / relative).is_file()
    ]
    skill_root = root / "skills" / "skill-matcher"
    skill_file = skill_root / "SKILL.md"
    for relative in REQUIRED_SKILL_FILES:
        if not (skill_root / relative).is_file():
            errors.append(f"missing skills/skill-matcher/{relative}")
    if not skill_file.is_file():
        return errors
    text = skill_file.read_text(encoding="utf-8")
    fields = read_frontmatter(text)
    if fields.get("name") != "skill-matcher":
        errors.append("SKILL.md name must be skill-matcher")
    description = fields.get("description", "")
    if not description:
        errors.append("SKILL.md description is required")
    if len(description) > 1024:
        errors.append("SKILL.md description exceeds 1024 characters")
    if len(text.splitlines()) > 500:
        errors.append("SKILL.md exceeds 500 lines")
    if not re.search(r"[A-Za-z]", description) or not re.search(r"[\u4e00-\u9fff]", description):
        errors.append("SKILL.md description must include English and Chinese trigger language")
    errors.extend(check_sensitive_content(root))
    if check_evals:
        errors.extend(check_trigger_evals(root / "evals" / "trigger_queries.json"))
        errors.extend(check_behavior_evals(root / "evals" / "behavior_cases.json"))
    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    errors = check_repository_contract(root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Public release contract is valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
