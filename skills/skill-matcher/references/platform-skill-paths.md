# 本机 Agent Skills 路径与宿主标签

## 使用原则

这些路径是发现候选的入口，不是“宿主必然加载”的保证。安装目标必须由目标宿主文档、已有配置或实际加载测试确认。脚本只在显式使用 `--discover-unmapped` 时发现未登记目录并标为 `Unmapped`。

## 用户级候选目录

| 宿主标签 | 候选目录 |
|---|---|
| Agent Shared | `~/.agents/skills` |
| Codex | `~/.codex/skills` |
| Claude | `~/.claude/skills` |
| Cursor | `~/.cursor/skills` |
| OpenClaw | `~/.openclaw/skills` |
| OpenClaw AutoClaw | `~/.openclaw-autoclaw/skills` |
| WorkBuddy | `~/.workbuddy/skills` |
| WorkBuddy Marketplace | `~/.workbuddy/skills-marketplace/skills` |
| CodeBuddy | `~/.codebuddy/skills` |
| CodeBuddy Marketplace | `~/.codebuddy/skills-marketplace/skills` |
| Qwen | `~/.qwen/skills` |
| Gemini Antigravity | `~/.gemini/antigravity-cli/skills` |
| OpenCode | `~/.config/opencode/skills` |
| Goose | `~/.config/goose/skills` |
| Devin | `~/.config/devin/skills` |
| OpenHands | `~/.openhands/skills` |
| TRAE CN | `~/.trae-cn/skills` |
| Qoder / Qoder CN / Qoder Work CN | `~/.qoder/skills`, `~/.qoder-cn/skills`, `~/.qoderworkcn/skills` |
| MiniMax | `~/.minimax/skills` |
| ZCode | `~/.zcode/skills` |
| MyAgents | `~/.myagents/skills` |
| Factory | `~/.factory/skills` |
| Hermes | `~/.hermes/skills` |
| PilotDeck | `~/.pilotdeck/skills` |

## 项目级候选目录

检查当前项目中的：

```text
.agents/skills
.codex/skills
.claude/skills
.cursor/skills
.github/skills
.openclaw/skills
.workbuddy/skills
.codebuddy/skills
```

`.github/skills` 标记为 GitHub Copilot 候选目录。其他未登记的项目目录必须保留真实路径并标记 `Unmapped`，直到文档或配置证明平台归属。

## 标签含义

- `global`：位于用户级目录；不表示所有项目自动启用。
- `workspace`：位于明确传入的项目目录。
- `unknown`：目录由通用扫描发现，既不是已登记用户级根目录，也不是用户明确传入的项目目录。
- `Unmapped`：发现了真实 Skills 目录，但没有足够证据映射到已登记宿主。
- 多宿主：同一个真实 SKILL.md 被多个根目录引用，通常是软链接或共享资产。

默认扫描只检查已登记根目录，不遍历整个 Home。只有用户明确要求寻找未知宿主目录时才增加 `--discover-unmapped`；该选项发现的目录使用 `unknown` 和 `Unmapped`，不能据此猜测平台归属。

## 当前机器的重新盘点

不要把历史数量写进本文件。先把当前 `SKILL.md` 所在目录解析为 `<skill-matcher-root>`，每次运行：

```bash
python3 "<skill-matcher-root>/scripts/discover_local_skills.py" \
  --workspace "$PWD" --roots-only --format markdown
```

数量、路径和宿主以本次输出为准。
