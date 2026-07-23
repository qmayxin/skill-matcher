# Skill Matcher

[中文说明](README.zh-CN.md) · [Report a bug](https://github.com/qmayxin/skill-matcher/issues/new?template=bug.yml) · [Request a source](https://github.com/qmayxin/skill-matcher/issues/new?template=source-request.yml)

Skill Matcher finds, verifies, compares, and installs Agent Skills across multiple hosts. It starts with skills already on your machine, searches public registries and GitHub when needed, and checks source files instead of trusting names, stars, or README claims.

## Why Skill Matcher

- Finds local skills before recommending another installation.
- Searches GitHub repository metadata and code independently.
- Includes low-star, new, personal, hidden-directory, and non-standard candidates in deep mode.
- Distinguishes an instruction-only `SKILL.md` from a working CLI, API, MCP, or automation.
- Checks compatibility, dependencies, permissions, licensing, maintenance, and implementation evidence.
- Reports unknown and blocked evidence explicitly instead of turning failures into zero results.

## Install

### Skills CLI

```bash
npx skills add qmayxin/skill-matcher --skill skill-matcher
```

### Codex

Ask Codex:

```text
$skill-installer install https://github.com/qmayxin/skill-matcher/tree/main/skills/skill-matcher
```

Restart the agent client if it does not reload installed skills automatically.

### Manual

Copy `skills/skill-matcher` into the skill directory supported by your agent. Do not copy the repository README, evaluation data, or GitHub configuration into the installed skill.

## Try it

```text
Find an Agent Skill that can turn research and narration into a short video.
Use standard mode, compare the top candidates, and tell me what evidence is still unknown.
```

```text
盘点我本机所有 Agent Skills，只看本地，不联网。
```

```text
Deep-search GitHub and public skill registries for interview-video production skills.
Do not filter by stars. Audit the final three candidates before recommending installation.
```

## Discovery modes

| Mode | Network | Purpose |
|---|---|---|
| `local` | No | Scan registered local and workspace skill roots |
| `standard` | Yes | Default; find and verify good candidates without claiming exhaustive coverage |
| `deep` | Yes | Complete the configured registries, repositories, GitHub A–F query matrix, and saturation checks |
| `audit` | Optional | Add implementation, permission, license, dependency, and execution verification to another mode |

Unknown folders under the home directory are not scanned by default. They require the explicit `--discover-unmapped` option.

## Requirements and privacy

- Python 3.10 or newer for bundled scripts.
- No third-party Python packages are required.
- GitHub search uses the GitHub CLI, `gh`.
- Authentication order: `GH_TOKEN`, `GITHUB_TOKEN`, then the `gh` keyring.
- A credential file is read only when the user explicitly supplies `--token-file <path>`.
- Tokens are passed to `gh` through the child-process environment, never command arguments or reports.
- Public discovery adds `is:public`; private repository discovery requires an explicit user request.
- Local inventory remains local. The script emits paths and metadata to the caller but does not upload them.

## Compatibility

The packaged skill follows the `SKILL.md` directory format and uses only `name` and `description` frontmatter fields for broad compatibility.

| Host | Discovery path documented | Runtime verified by this project |
|---|---:|---:|
| Codex | Yes | macOS |
| Claude Code | Yes | Not yet |
| Cursor | Yes | Not yet |
| OpenCode | Yes | Not yet |
| OpenClaw | Yes | Not yet |
| GitHub Copilot | Workspace path documented | Not yet |
| WorkBuddy / CodeBuddy | Yes | macOS |

“Not yet” is not a compatibility claim. Contributions with reproducible host-loading evidence are welcome.

## Repository layout

```text
skills/skill-matcher/   Installable Agent Skill
evals/                  Trigger and behavior evaluation cases
examples/               Reproducible usage scenarios
scripts/                Public-release validation
tests/                  Repository-level tests
.github/                CI and contribution templates
```

## Development

```bash
python3 -m unittest discover -s skills/skill-matcher/tests -v
python3 -m unittest discover -s tests -v
python3 scripts/validate_public_release.py
python3 -m py_compile \
  skills/skill-matcher/scripts/*.py \
  scripts/validate_public_release.py
```

The CI matrix runs on Linux, macOS, and Windows with supported Python versions. See [CONTRIBUTING.md](CONTRIBUTING.md) before changing host paths, search coverage, credentials, or installation behavior.

## Project status

The repository is in public preview (`0.1.0`). Search coverage can be completed according to a declared mode, but no tool can prove that it has mathematically exhausted GitHub or the internet.

## License

Copyright © the Skill Matcher contributors.

Licensed under the [GNU General Public License v3.0](LICENSE).
