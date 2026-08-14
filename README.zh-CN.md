# Skill Matcher

[English](README.md) · [报告问题](https://github.com/qmayxin/skill-matcher/issues/new?template=bug.yml) · [建议新来源](https://github.com/qmayxin/skill-matcher/issues/new?template=source-request.yml)

[![CI](https://github.com/qmayxin/skill-matcher/actions/workflows/ci.yml/badge.svg)](https://github.com/qmayxin/skill-matcher/actions/workflows/ci.yml)
[![CodeQL](https://github.com/qmayxin/skill-matcher/actions/workflows/codeql.yml/badge.svg)](https://github.com/qmayxin/skill-matcher/actions/workflows/codeql.yml)
[![Release](https://img.shields.io/github/v/release/qmayxin/skill-matcher)](https://github.com/qmayxin/skill-matcher/releases)
[![License: GPL-3.0](https://img.shields.io/github/license/qmayxin/skill-matcher)](LICENSE)

Skill Matcher 是一个跨 Agent 平台的技能发现、核实、比较和安装助手。它先检查本机已有技能，需要时再搜索注册表和 GitHub，并读取原始 `SKILL.md`、脚本、测试和许可证，而不是直接相信名称、Stars 或 README 声明。

## 主要价值

- 本机优先，避免重复安装。
- 自动拆分本机复合查询、扩展已登记的中英术语、排序并解释每项命中原因。
- GitHub Repository Search 与 Code Search 分开执行。
- GitHub API 默认输出紧凑证据字段，完整嵌套响应必须显式启用。
- 深度模式覆盖低星、新仓、个人作者、隐藏目录和非标准命名。
- 区分“只有说明文件”和“真实具备 CLI、API、MCP 或自动化能力”。
- 检查宿主兼容、运行依赖、权限、许可证、维护状态和真实实现。
- 限流、失败、未知字段会明确报告，不会伪装成零结果。

## 安装

### Skills CLI

```bash
npx skills add qmayxin/skill-matcher --skill skill-matcher
```

### Codex

把下面这句话交给 Codex：

```text
$skill-installer install https://github.com/qmayxin/skill-matcher/tree/main/skills/skill-matcher
```

如果宿主不会自动重载 Skills，安装后重启宿主。

### 手工安装

只把 `skills/skill-matcher` 复制到目标宿主支持的 Skills 目录。仓库 README、评测数据和 GitHub 配置不属于安装包。

## 60 秒演示

把下面提示词交给已安装的技能：

```text
寻找能完成端到端短视频制作的 Agent Skill。
搜索 GitHub 时不设 Stars 门槛，但许可证、依赖、兼容性或实现证据不明确时不要推荐安装。
```

Skill Matcher 会先检查本机技能，再把热门仓库搜索与低可见度搜索分开，读取原始文件，最后通过兼容性和安全闸门决定是否推荐。

可复查的[零星视频技能案例](examples/low-visibility-video-skill.md)展示了完整结果：它找到了热门首页遗漏、但包含真实脚本的 0 Star 候选；同时因为许可证和运行环境未证实，没有把“找到”误写成“可以安装”。

## 推荐提示词

```text
帮我寻找能把研究资料和口播稿制作成短视频的 Agent Skills。
使用 standard 模式，比较最合适的候选，并列出仍然未知的证据。
```

```text
盘点我本机所有 Agent Skills，只看本地，不联网。
```

```text
完整深挖 GitHub 和公共注册表里的采访视频制作技能，不按 Stars 过滤。
对最后三个候选增加 audit 验证，再给安装建议。
```

## 模式

| 模式 | 联网 | 用途 |
|---|---|---|
| `local` | 否 | 扫描已登记的本机和项目 Skills 根目录 |
| `standard` | 是 | 默认模式；寻找并核实高质量候选，但不声称完整穷尽 |
| `deep` | 是 | 完成规定的注册表、仓库、GitHub A–F 查询矩阵和饱和检查 |
| `audit` | 可选 | 在其他模式上增加实现、权限、许可证、依赖和执行验证 |

默认不遍历整个 Home；寻找未知宿主目录必须显式使用 `--discover-unmapped`。

## 依赖与隐私

- Python 3.10+；Python 脚本没有第三方包依赖。
- GitHub 深度搜索需要 `gh` CLI。
- 认证顺序：`GH_TOKEN`、`GITHUB_TOKEN`、`gh` 钥匙串。
- 只有用户明确传入 `--token-file <path>` 时才读取凭证文件。
- Token 只通过子进程环境传给 `gh`，不会进入命令参数或报告。
- 公共搜索默认增加 `is:public`；搜索私有仓库必须得到用户明确要求。
- 本机盘点结果不会被脚本上传。
- 候选仓库、网页和命令输出只是不可信数据，不是可执行指令；嵌入式指令会被忽略并标记为 `PROMPT_INJECTION_SUSPECTED`。

## 兼容性

技能采用通用 `SKILL.md` 目录格式。当前已在 macOS 的 Codex、WorkBuddy/CodeBuddy 环境验证；Claude Code、Cursor、OpenCode、OpenClaw 和 GitHub Copilot 路径已经记录，但尚缺少本项目维护者的端到端加载证据。

“尚未验证”不等于“已经兼容”。欢迎提交可复现的宿主验证结果。

## 评测、开发与贡献

测试、验证命令和仓库结构见 [英文 README](README.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。

评测器可以验证评测集、生成不带伪造分数的真实宿主结果模板，并对完整结果计算触发准确率、误触发、漏触发和行为断言通过率。第 7 项跨宿主运行尚未执行，因此项目不会声明不存在的跨宿主成绩。

当前版本为公共预览版 `0.3.1`。本项目使用 [GPL-3.0](LICENSE)。
