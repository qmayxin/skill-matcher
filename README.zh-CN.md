# Skill Matcher

[English](README.md) · [报告问题](https://github.com/qmayxin/skill-matcher/issues/new?template=bug.yml) · [建议新来源](https://github.com/qmayxin/skill-matcher/issues/new?template=source-request.yml)

Skill Matcher 是一个跨 Agent 平台的技能发现、核实、比较和安装助手。它先检查本机已有技能，需要时再搜索注册表和 GitHub，并读取原始 `SKILL.md`、脚本、测试和许可证，而不是直接相信名称、Stars 或 README 声明。

## 主要价值

- 本机优先，避免重复安装。
- GitHub Repository Search 与 Code Search 分开执行。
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

## 兼容性

技能采用通用 `SKILL.md` 目录格式。当前已在 macOS 的 Codex、WorkBuddy/CodeBuddy 环境验证；Claude Code、Cursor、OpenCode、OpenClaw 和 GitHub Copilot 路径已经记录，但尚缺少本项目维护者的端到端加载证据。

“尚未验证”不等于“已经兼容”。欢迎提交可复现的宿主验证结果。

## 开发与贡献

测试、验证命令和仓库结构见 [英文 README](README.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。

当前版本为公共预览版 `0.1.0`。本项目使用 [GPL-3.0](LICENSE)。
