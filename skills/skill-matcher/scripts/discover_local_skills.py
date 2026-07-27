#!/usr/bin/env python3
"""Inventory Agent Skill directories without assuming a single host platform."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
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

QUERY_ALIAS_GROUPS = {
    "video": ("视频", "影片", "短片", "video"),
    "short-video": (
        "短视频",
        "short video",
        "short-form video",
        "short form video",
        "shorts",
        "reels",
    ),
    "short-drama": ("短剧", "short drama", "micro drama", "vertical drama"),
    "film-tv": ("影视剧", "电影", "电视剧", "film", "movie", "tv series", "television drama"),
    "music-video": ("mv", "音乐视频", "music video"),
    "advertising-video": ("广告片", "广告视频", "commercial", "advertising video", "ad video"),
    "promo-video": (
        "宣传片",
        "宣传视频",
        "promotional video",
        "promo video",
        "brand video",
    ),
    "vlog": ("vlog", "video blog"),
    "travel": ("旅行", "旅游", "travel"),
    "podcast": ("播客", "podcast"),
    "interview": ("对谈", "采访", "访谈", "interview", "talking head", "talking-head"),
    "narrative-film": ("故事片", "narrative film", "fiction film"),
    "history-story": ("历史剧", "历史故事", "historical drama", "historical story", "history"),
    "animation": ("动画片", "动画", "animation", "animated video"),
    "children": ("儿童片", "儿童", "少儿", "children", "child", "kids"),
    "screenplay": ("剧本", "脚本", "script", "screenplay"),
    "poetry": ("诗词", "诗歌", "poetry", "poem"),
    "emotion": ("情感", "情绪", "emotion", "emotional"),
    "philosophy": ("哲理", "哲学", "philosophy", "philosophical"),
    "montage": ("混剪", "蒙太奇", "montage", "mashup"),
    "storyboard": ("分镜", "storyboard"),
}

QUERY_SPLIT_RE = re.compile(r"[\s,，、。.!！?？;；:：/|()（）\[\]{}]+")
LATIN_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+._-]*", re.IGNORECASE)
CJK_RUN_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
LEADING_INTENT_TERMS = (
    "请帮我",
    "帮我",
    "我想要",
    "有没有",
    "寻找",
    "查找",
    "搜索",
    "创作",
    "制作",
    "生成",
    "需要",
    "关于",
    "用于",
)
LATIN_STOPWORDS = {
    "a",
    "an",
    "and",
    "for",
    "find",
    "i",
    "me",
    "need",
    "of",
    "or",
    "please",
    "skill",
    "skills",
    "the",
    "to",
    "with",
}
NEGATION_CUES = (
    "不支持",
    "不适用",
    "不负责",
    "不包含",
    "不提供",
    "不处理",
    "不覆盖",
    "不会",
    "不能",
    "排除",
    "does not",
    "doesn't",
    "do not",
    "don't",
    "not support",
    "not for",
    "exclude",
    "excluding",
    "without",
    "out of scope",
)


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


def _normalize_text(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold()


def _term_pattern(term: str) -> re.Pattern[str]:
    escaped = re.escape(term)
    if term and all(character.isascii() for character in term) and any(
        character.isalnum() for character in term
    ):
        suffix = ""
        if len(term) >= 4 and not term.endswith(("s", "ed", "ing")):
            suffix = r"(?:s|es|ed|ing)?"
        return re.compile(rf"(?<![a-z0-9]){escaped}{suffix}(?![a-z0-9])")
    return re.compile(escaped)


def _strip_leading_intent(value: str) -> str:
    stripped = value
    changed = True
    while changed:
        changed = False
        for prefix in LEADING_INTENT_TERMS:
            if stripped.startswith(prefix):
                stripped = stripped[len(prefix) :]
                changed = True
                break
    return stripped


def _alias_spans(query: str) -> list[dict]:
    candidates: list[dict] = []
    for canonical, aliases in QUERY_ALIAS_GROUPS.items():
        for alias in aliases:
            normalized_alias = _normalize_text(alias)
            for match in _term_pattern(normalized_alias).finditer(query):
                candidates.append(
                    {
                        "start": match.start(),
                        "end": match.end(),
                        "canonical": canonical,
                        "source": normalized_alias,
                        "aliases": tuple(_normalize_text(item) for item in aliases),
                    }
                )

    selected: list[dict] = []
    occupied: list[tuple[int, int]] = []
    for candidate in sorted(
        candidates,
        key=lambda item: (-(item["end"] - item["start"]), item["start"], item["canonical"]),
    ):
        span = (candidate["start"], candidate["end"])
        if any(span[0] < other[1] and other[0] < span[1] for other in occupied):
            continue
        selected.append(candidate)
        occupied.append(span)
    return sorted(selected, key=lambda item: item["start"])


def extract_query_concepts(queries: Iterable[str]) -> list[dict]:
    """Turn natural-language queries into deterministic bilingual search concepts."""
    concepts: list[dict] = []
    seen: set[str] = set()

    def add(canonical: str, source: str, aliases: Iterable[str]) -> None:
        if canonical in seen:
            return
        normalized_aliases = tuple(
            dict.fromkeys(_normalize_text(alias) for alias in aliases if alias.strip())
        )
        if not normalized_aliases:
            return
        seen.add(canonical)
        concepts.append(
            {
                "canonical": canonical,
                "source": _normalize_text(source),
                "aliases": normalized_aliases,
            }
        )

    for raw_query in queries:
        normalized_query = _normalize_text(raw_query).strip()
        if not normalized_query:
            continue
        selected_aliases = _alias_spans(normalized_query)
        for item in selected_aliases:
            add(item["canonical"], item["source"], item["aliases"])

        covered_aliases = {
            alias for concept in concepts for alias in concept["aliases"]
        }
        for segment in QUERY_SPLIT_RE.split(normalized_query):
            segment = _strip_leading_intent(segment.strip())
            if not segment:
                continue
            for token in LATIN_TOKEN_RE.findall(segment):
                if token not in LATIN_STOPWORDS and token not in covered_aliases:
                    add(f"literal:{token}", token, (token,))
            for run in CJK_RUN_RE.findall(segment):
                run = _strip_leading_intent(run)
                if len(run) < 2:
                    continue
                if not any(alias in run for alias in covered_aliases):
                    add(f"literal:{run}", run, (run,))
    return concepts


def _is_negated(text: str, start: int) -> bool:
    clause_start = max(
        text.rfind(separator, 0, start)
        for separator in ("\n", "。", "；", ";", "！", "!", "？", "?", "，", ",")
    )
    prefix = text[max(clause_start + 1, start - 48) : start]
    return any(cue in prefix for cue in NEGATION_CUES)


def _find_term(text: str, term: str) -> tuple[bool, bool]:
    positive = False
    negated = False
    for match in _term_pattern(term).finditer(text):
        if _is_negated(text, match.start()):
            negated = True
        else:
            positive = True
    return positive, negated


def _match_skill(skill: dict, concepts: list[dict]) -> dict | None:
    name = _normalize_text(str(skill.get("name", "")))
    description = _normalize_text(str(skill.get("description", "")))
    reasons: list[str] = []
    matched_concepts: list[str] = []
    alias_matches: list[dict[str, str]] = []
    negated_terms: set[str] = set()
    raw_score = 0.0

    for concept in concepts:
        source = concept["source"]
        ordered_terms = [source, *[term for term in concept["aliases"] if term != source]]
        evidence = None
        for field_name, text, base_score in (
            ("name", name, 16.0),
            ("description", description, 10.0),
        ):
            for term in ordered_terms:
                positive, negated = _find_term(text, term)
                if negated:
                    negated_terms.add(term)
                if not positive:
                    continue
                direct = term == source
                evidence = {
                    "term": term,
                    "field": field_name,
                    "direct": direct,
                    "score": base_score + (4.0 if direct else 0.0),
                }
                break
            if evidence:
                break
        if not evidence:
            continue
        matched_concepts.append(concept["canonical"])
        raw_score += evidence["score"]
        if evidence["term"] == source:
            reasons.append(f"{source} ({evidence['field']})")
        else:
            reasons.append(f"{source} → {evidence['term']} ({evidence['field']})")
            alias_matches.append(
                {
                    "query": source,
                    "matched": evidence["term"],
                    "field": evidence["field"],
                }
            )

    if not matched_concepts:
        if negated_terms:
            return {
                "excluded": True,
                "negated_terms": sorted(negated_terms),
            }
        return None

    coverage = len(matched_concepts) / len(concepts) if concepts else 0.0
    evidence_quality = raw_score / (20.0 * len(matched_concepts))
    return {
        "score": round(
            min(100.0, 100.0 * (0.7 * coverage + 0.3 * evidence_quality)),
            1,
        ),
        "coverage": round(coverage, 3),
        "matched_concepts": matched_concepts,
        "reasons": reasons,
        "alias_matches": alias_matches,
        "ignored_negated_terms": sorted(negated_terms),
    }


def filter_inventory(inventory: dict, queries: Iterable[str]) -> dict:
    query_list = [query for query in queries if query.strip()]
    if not query_list:
        return inventory
    concepts = extract_query_concepts(query_list)
    matched_skills: list[dict] = []
    negated_matches: list[dict] = []
    for skill in inventory["skills"]:
        match = _match_skill(skill, concepts)
        if match is None:
            continue
        if match.get("excluded"):
            negated_matches.append(
                {"name": skill.get("name", ""), "terms": match["negated_terms"]}
            )
            continue
        matched_skill = dict(skill)
        matched_skill["match"] = match
        matched_skills.append(matched_skill)
    matched_skills.sort(
        key=lambda skill: (
            -skill["match"]["score"],
            -len(skill["match"]["matched_concepts"]),
            str(skill.get("name", "")).casefold(),
        )
    )
    filtered = dict(inventory)
    filtered["skills"] = matched_skills
    filtered["query_concepts"] = [
        {"concept": concept["canonical"], "source": concept["source"]}
        for concept in concepts
    ]
    filtered["matched_skill_count"] = len(matched_skills)
    filtered["queries"] = query_list
    filtered["negated_match_count"] = len(negated_matches)
    filtered["negated_matches"] = negated_matches[:50]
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
    has_match_evidence = any("match" in skill for skill in inventory["skills"])
    if has_match_evidence:
        lines.extend(
            [
                "\n## Skills\n",
                "| Skill | Score | Match evidence | Host(s) | Scope | Description |",
                "|---|---:|---|---|---|---|",
            ]
        )
    else:
        lines.extend(
            [
                "\n## Skills\n",
                "| Skill | Host(s) | Scope | Description |",
                "|---|---|---|---|",
            ]
        )
    for skill in inventory["skills"]:
        description = skill["description"].replace("|", "\\|")
        if len(description) > 120:
            description = description[:117] + "..."
        if has_match_evidence:
            reasons = "; ".join(skill["match"]["reasons"][:4]).replace("|", "\\|")
            lines.append(
                f"| {skill['name']} | {skill['match']['score']:.1f} | {reasons} | "
                f"{', '.join(skill['hosts'])} | {skill['scope']} | {description} |"
            )
        else:
            lines.append(
                f"| {skill['name']} | {', '.join(skill['hosts'])} | "
                f"{skill['scope']} | {description} |"
            )
    return "\n".join(lines) + "\n"


def _supports_encoding(value: str, encoding: str | None) -> bool:
    if not encoding:
        return True
    try:
        value.encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


def render_json(payload: dict, encoding: str | None = None) -> str:
    rendered = json.dumps(payload, ensure_ascii=False, indent=2)
    if _supports_encoding(rendered, encoding):
        return rendered
    return json.dumps(payload, ensure_ascii=True, indent=2)


def render_for_stream(value: str, encoding: str | None) -> str:
    if _supports_encoding(value, encoding) or not encoding:
        return value
    return value.encode(encoding, errors="backslashreplace").decode(encoding)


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
    output_encoding = getattr(sys.stdout, "encoding", None)
    if args.format == "json":
        sys.stdout.write(render_json(inventory, output_encoding) + "\n")
    else:
        sys.stdout.write(render_for_stream(render_markdown(inventory), output_encoding))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
