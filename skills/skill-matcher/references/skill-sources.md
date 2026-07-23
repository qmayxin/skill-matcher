# 外部技能源注册表

> 核实基线：2026-07-16。每次运行仍需重新确认仓库未归档、默认分支、许可证和上游地址。

## 目录

1. 准入标准
2. 全局强制源
3. 条件强制源
4. 补充策展源
5. 弃用与排除
6. 证据记录

## 1. 准入标准

进入全局强制清单至少满足一项：

- Agent Skills 规范或宿主官方现行目录；
- 通用注册表，能追溯到上游仓库和原始 `SKILL.md`；
- 活跃维护的大型跨宿主技能仓库，含真实 `SKILL.md`、许可证与安装说明；
- 专门策展 Agent Skills，外链可追到上游且有明确质量门槛。

官方托管、热门或高星不等于技能安全。所有候选仍需逐技能核实许可证、脚本、权限和依赖。

## 2. 全局强制源

本节是 `deep` 模式的完整来源清单。`standard` 按 [mode-policy.md](mode-policy.md) 选择主要来源并把其余来源标为 `NOT_IN_MODE`；不得把未进入当前模式写成已完成或零候选。

### 2.1 规范基线

| 来源 | URL | 处理要求 |
|---|---|---|
| Agent Skills 规范 | `https://agentskills.io/specification`、`https://github.com/agentskills/agentskills` | 用于格式和兼容性判断，不计入候选数量；参考实现不能代替生产安全审查。 |

### 2.2 注册表

| 来源 | URL | 处理要求 |
|---|---|---|
| skills.sh | `https://skills.sh`、`https://skills.sh/docs/api` | 跑完中英文查询与分页；详情追到上游。聚合安全标签只作线索。 |
| ClawHub | `https://clawhub.ai` | 跑完中英文查询与分页/API；核实发布者、版本、签名/审计与上游。 |
| askill | `https://askill.sh` | 跑完中英文查询与分页；AI 评分不能替代源码和权限审查。 |

### 2.3 官方现行目录

| 来源 | URL | 定位与注意事项 |
|---|---|---|
| Anthropic Skills | `https://github.com/anthropics/skills` | 官方实现和示例；许可证混合，文档技能含 source-available 条款。 |
| Claude 官方插件目录 | `https://github.com/anthropics/claude-plugins-official` | 扫描 marketplace manifest，并追到固定提交和外部上游；官方目录可能含第三方组件。 |
| OpenAI Plugins | `https://github.com/openai/plugins` | 当前 Codex 官方目录；替代已弃用的 `openai/skills`。仓库无统一许可证，逐插件核实。 |
| Awesome GitHub Copilot | `https://github.com/github/awesome-copilot` | GitHub 官方托管的社区集合，含真实 Skills；不得表述为“全部由 GitHub 安全审计”。 |

### 2.4 大型跨宿主技能仓库

| 来源 | URL | 纳入原因 |
|---|---|---|
| wshobson/agents | `https://github.com/wshobson/agents` | 大量真实 Skills、MIT、明确支持多个主流宿主和安装路径。 |
| alirezarezvani/claude-skills | `https://github.com/alirezarezvani/claude-skills` | 大型技能与工具库、MIT、提供多宿主安装/转换；脚本仍需逐项审查。 |

### 2.5 GitHub 平台长尾发现

| 来源 | URL | 处理要求 |
|---|---|---|
| GitHub Repository Search + Code Search | `https://github.com/search`、GitHub REST/GraphQL API、`gh search repos`、`gh search code` | 必须同时跑仓库与代码搜索，覆盖双语、能力链、实现指纹、质量闸门、自用语义、低星/新仓和隐藏 Skills 目录；不设 Stars 准入线。按 [github-long-tail-search.md](github-long-tail-search.md) 记录查询矩阵、原创去重、真实性验证和完成证据。 |

GitHub 是平台级发现源，不可能遍历全部仓库；`COMPLETED` 表示规定查询矩阵与饱和检查完成，不表示“GitHub 上不存在其他未索引、私有或非标准候选”。

### 2.6 强制策展仓库

| 来源 | URL | 纳入原因 |
|---|---|---|
| VoltAgent/awesome-agent-skills | `https://github.com/VoltAgent/awesome-agent-skills` | 专门策展跨宿主 Agent Skills，有贡献门槛，条目可追上游。 |
| ComposioHQ/awesome-claude-skills | `https://github.com/ComposioHQ/awesome-claude-skills` | 大量实际 `SKILL.md` 与外部条目；逐技能核实许可证，不能沿用 README 的概括声明。 |

“全部策展仓库”指本表全部仓库，加上本轮实际采用的新策展仓库。不得因已找到高分技能而跳过。

## 3. 条件强制源

任务、目标宿主或关键词命中相应领域时，加入强制台账并完整运行：

| 触发领域/宿主 | 来源 |
|---|---|
| Google、Google Cloud、GKE、Ads、Gemini Enterprise | `https://github.com/google/skills` |
| Gemini API | `https://github.com/google-gemini/gemini-skills`；必须注明仓库自述为非正式支持产品 |
| Microsoft SDK、Foundry | `https://github.com/microsoft/skills` |
| Azure、Microsoft Cloud | `https://github.com/microsoft/azure-skills` |
| NVIDIA、CUDA、Jetson、NeMo | `https://github.com/NVIDIA/skills`；优先验证 skill card、评测与 OMS 签名 |
| Hugging Face、模型、数据集、训练、Gradio | `https://github.com/huggingface/skills` |
| Cursor 目标宿主 | `https://cursor.com/marketplace`；详情追到发布者仓库 |
| Vercel、Next.js、React | `https://github.com/vercel-labs/agent-skills`；许可证未知时不得直接推荐安装 |
| 软件工程、TDD、调试、规划 | `https://github.com/obra/superpowers` |
| Claude Code 专用工具 | `https://github.com/daymade/claude-code-skills`；优先 marketplace，避免推荐 `curl \| bash` |

## 4. 补充策展源

`deep` 完成全局强制源后按任务相关性使用；一旦实际采用，就加入本轮台账并跑完：

- `https://github.com/travisvn/awesome-claude-skills`：纯外链清单、无实际 `SKILL.md`，覆盖较小。
- `https://github.com/kodustech/awesome-agent-skills`：软件工程导向、上游可追溯性较好，但许可证和贡献文件证据不完整。
- `https://github.com/heilcheng/awesome-agent-skills`：MIT，有质量规则；部分条目先到聚合页，必须二次追溯。
- `https://github.com/Prat011/awesome-llm-skills`：含实际技能，但兼容性说明可能过时且与其他集合重复。
- `https://github.com/libukai/awesome-agent-skills`：中文生态补充；许可证和仓库卫生不足，不能直接安装。
- `https://github.com/sickn33/agentic-awesome-skills`：大型可安装语料库，重复和镜像较多；适合补漏，不做每轮全量强制。
- `https://github.com/skillmatic-ai/awesome-agent-skills`：元目录，用于发现规范、市场和新仓库，不用于直接证明技能质量。

## 5. 弃用与排除

- `https://github.com/openai/skills`：官方已标记 deprecated，只作历史重定向，现行源为 `openai/plugins`。
- `agentskills/skills-ref`：只作格式参考，官方说明不适合生产验证。
- `junminhong/awesome-agent-skills`：实际技能和有效外链过少，不进入搜索清单。
- `danielrosehill/Useful-AI-Agent-Skills`：停止更新且无许可证，不进入强制清单。
- `hesreallyhim/awesome-claude-code`：高质量综合资源，但混合工具、教程、插件和技能，不作为技能专用源。

## 6. 证据记录

每个来源记录：URL、访问日期、类型、默认分支/版本、终态、查询轮次、分页或遍历终点、扫描文件数、相关候选数、许可证、安全/权限线索和失败证据。

注册表、策展页和 marketplace 只用于发现；最终结论必须回到上游 `SKILL.md`、manifest、脚本、许可证和发布记录。不要写未经本次查询核实的总量、星标、下载量或“最大市场”等结论。
