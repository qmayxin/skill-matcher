# GitHub 长尾技能检索

## 目录

1. 目标与边界
2. 查询词构造
3. 六类强制查询
4. 认证 GitHub API 增强方案
5. 候选初筛
6. 原创与重复判断
7. 实现真实性检查
8. 验证等级
9. 完成条件
10. 记录模板

## 1. 目标与边界

用于发现未进入注册表或策展仓库的个人作者、自用、低星、新建、隐藏目录和非标准命名 Skills。

GitHub 搜索不能证明数学意义的“全部”：私有仓库、未索引内容、删除仓库和完全不含可搜索语义的项目不可见。报告必须写明这个边界，不能把查询完成表述为“GitHub 已穷尽”。

GitHub CLI 当前会提示 `gh search code` 使用旧版代码搜索引擎，结果可能与 `github.com` 的现代 Code Search 不一致。环境允许时，对高价值代码查询族同时使用网页 Code Search 与 CLI/API：网页入口用于补足索引和新语法，CLI/API 用于保存可复现查询与结构化结果。两者结果合并去重，不能用其中一个入口的空结果证明“没有候选”。

## 2. 查询词构造

从任务生成以下词组，不只使用任务总称：

| 词组 | 内容 |
|---|---|
| 核心词 | 用户直接描述的 3–5 组中英文能力词 |
| 上游词 | 输入、发现、研究、采集、检索、分析 |
| 下游词 | 生成、导出、渲染、发布、同步、交付 |
| 闸门词 | 事实核验、引用、证据、许可证、审核、QA、验证 |
| 实现指纹 | 预期框架、CLI、文件名、数据格式、API、运行时 |
| 自用语义 | 自用、个人工作流、我的自动化、daily、factory、pipeline、studio、workflow |

每个重要能力至少准备一个中文词、一个英文词、一个同义词和一个实现指纹。复杂链路还要组合相邻两环，例如“研究+口播”“transcript+remotion”。

## 3. 六类强制查询

仓库搜索与代码搜索都必须使用；高价值代码查询还要按上节做网页与 CLI/API 双入口复核。查询语法按当前 GitHub/CLI 能力调整并保存实际命令。

### A. 精确 Skill 文件

```text
<中文能力> filename:SKILL.md
<english capability> filename:SKILL.md
<相邻环节1> <相邻环节2> filename:SKILL.md
```

同时尝试 `skill.md`、`SKILL.MD` 或仓库树枚举，不能假设大小写统一。

### B. 隐藏和项目级目录

对高价值关键词检查：

```text
path:.agents/skills
path:.agent/skills
path:.claude/skills
path:.github/skills
path:skills
```

路径限定检索不可用时，先用普通 Code Search 找候选仓库，再读取完整目录树。

### C. 仓库名称、描述与 README

```text
<能力> agent skill in:name,description,readme
<能力> automation workflow in:name,description,readme
<完整交付物> pipeline in:name,description,readme
```

分别查看相关性和最近更新排序；不添加 `stars:>N`。README 命中只生成线索，不生成最终结论。

### D. 实现指纹

用用户成功标准推导可观察实现，例如：

```text
<能力> <框架或 CLI> filename:SKILL.md
<输入格式> <输出格式> filename:SKILL.md
<关键脚本名或命令> in:readme
```

实现指纹能找到标题不相关但代码真实的个人工作流。

### E. 质量与证据闸门

组合核心能力与 `fact check`、`primary source`、`citation`、`evidence`、`license`、`manifest`、`QA`、`事实核验`、`一手来源`、`素材溯源` 等词。此类查询用于区分“能生成”与“能可信交付”。

### F. 自用与低可见度语义

组合核心能力与 `自用`、`个人`、`日更`、`工作流`、`factory`、`studio`、`daily`、`pipeline`、`autopilot`。检查 0 Star、新建、作者 dotfiles 和小型独立仓库；Stars 只作社区信号，不作发现门槛。

## 4. 认证 GitHub API 增强方案

进入 GitHub 长尾检索时，使用 `<skill-matcher-root>/scripts/github_api_search.py` 启动认证 API 检索轨。脚本按环境变量、明确 Token 文件和 GitHub CLI 钥匙串依次解析凭证，补强稳定性、结构化分页和仓库取证，但不替代网页现代 Code Search。

### 4.1 凭证与安全边界

- 优先使用 `GH_TOKEN` 或 `GITHUB_TOKEN`；没有环境变量时，让 `gh api` 使用现有 GitHub CLI 钥匙串。以实际 `auth` 成功为准，不根据凭证来源猜测权限。
- 只有用户明确传入 `--token-file <path>` 时才解析凭证文件；不得 `source`、执行或默认探测任何个人凭证文件。
- 不接受包含 Token 明文的命令行参数、URL、查询字符串、日志或报告；不执行 `echo`、`env`、`set`、`gh auth token` 等可能暴露凭证的检查。
- 只用 `gh auth status --hostname github.com` 验证认证状态，用 `/rate_limit` 验证实际额度。Token 类型、权限、资源归属未核实时写“未知”，不要按变量名猜。
- 公共技能发现默认加 `is:public`。只有用户明确要求搜索其可访问的私有仓库时才扩大可见性，并避免在公共报告中泄露私有仓库内容。
- 使用最小只读权限和有效期；技能发现不需要仓库写入、管理、工作流或组织管理权限。

GitHub Actions 内置的 `GITHUB_TOKEN` 受工作流仓库和 `permissions` 限制；本机 PAT、GitHub App Token 与 Actions Token 不是同一种权限模型。认证提高一般 REST 可用额度，但 Search、Code Search 与 GraphQL 各有独立限额，必须读取实时返回值，不能假设 Token 会解除 Code Search 限流。

### 4.2 启动检查

先执行不泄露 Token 的入口并保存结构化额度：

```bash
python3 "<skill-matcher-root>/scripts/github_api_search.py" \
  auth
```

需要显式文件凭证时，改用 `--token-file <path> auth`。`auth` 只输出凭证来源标签、账户和限额，不输出 Token。`/rate_limit` 不消耗 REST 主额度，但其值只代表读取时刻。文件权限过宽时脚本输出警告，不静默忽略。
读取输出时分别核对 `.resources.core`、`.resources.search`、`.resources.code_search` 和 `.resources.graphql`；这些额度相互独立，不能用 `core` 的剩余额度推断搜索额度。

### 4.3 三段式 API 检索

**第一段：Repository Search 广泛发现。**

对 C、F 查询族使用 `/search/repositories`，每页请求允许的最大结果数，并保存 `total_count`、`incomplete_results`、分页数和实际查询。结果过宽时按 `created:`、`pushed:`、语言、主题或互斥关键词切成不重叠分片；每个分片独立分页和去重，不能只换排序重复读取同一结果窗口。

```bash
python3 "<skill-matcher-root>/scripts/github_api_search.py" repo-search \
  '<能力词> agent skill is:public'
```

默认 `compact` 格式保留查询、入口、总数、分页数、唯一结果数、窗口耗尽状态，以及候选的名称、URL、描述、Stars、许可证、更新时间等取证字段，同时删除 GitHub 重复嵌套对象。只有需要把原始响应保存到模型上下文之外时才使用 `--format full`；不得把 full 结果直接加载进会话上下文。

**第二段：目录树 API 批量枚举。**

对仓库搜索得到的唯一候选，使用一般 REST `core` 额度读取仓库元数据、默认分支和递归目录树；枚举 `SKILL.md`、`skill.md`、隐藏 Skills 路径、manifest、脚本、测试和许可证。这一步能把大量工作从每分钟额度较低的 Code Search 迁移到一般 REST 桶。

```bash
python3 "<skill-matcher-root>/scripts/github_api_search.py" tree <owner>/<repo>
```

若目录树响应的 `truncated` 为 `true`，不得把缺失路径判为不存在；改用 Contents API 分层遍历，或在临时目录只读浅克隆后用 `rg --files` 枚举。读取高价值候选的原始 `SKILL.md` 后再建立证据卡。

**第三段：Code Search 精确补漏。**

对 A、B、D、E 查询族使用 `/search/code` 或 `gh search code`。它仍消耗独立 `code_search` 桶，因此只投放高信息增益的精确文件名、隐藏路径和实现指纹查询，不用它逐仓库枚举。

```bash
python3 "<skill-matcher-root>/scripts/github_api_search.py" code-search \
  '<实现指纹> filename:SKILL.md'
```

Code Search 同样默认输出紧凑的路径、URL、提交 SHA 和仓库标识。`--format full` 是显式取证归档入口，不是日常搜索默认值。

Code Search API 与网页现代 Code Search 的索引和语法可能不同。高价值查询必须保留网页入口复核；两边结果合并去重，任一入口空结果都不能单独证明不存在。

### 4.4 限流与失败恢复

由 `scripts/github_api_search.py` 在每个 API 请求上执行以下恢复规则；调用者记录其最终输出：

1. `remaining=0`：读取 `reset`，等待到该 Unix 时间再加 2 秒，原样重跑同一查询。
2. HTTP `429`，或 HTTP `403` 且响应指向主/次级限流：遵守 `Retry-After`；没有该头时遵守 `x-ratelimit-reset`，降低并发后原样重跑。
3. `EOF`、连接重置、HTTP `5xx`：按 2、5、10 秒退避，最多重试 3 次；三次都失败才记录 `BLOCKED`。
4. HTTP `401`：停止认证轨，报告 Token 无效或已过期；不要回退到可能掩盖权限问题的匿名结论。
5. HTTP `422`：保存查询与响应，修正语法或查询长度；不得改写成更宽泛查询后假装原查询完成。

任何失败的查询都必须保留“原查询、入口、HTTP/网络错误、重试次数、最终状态”。不得把限流、超时、`incomplete_results=true`、`truncated=true` 或瞬时错误记为“0 个候选”。

### 4.5 分页、分片与完成判定

- 保存每个页面的查询、页码、返回数和唯一仓库数；空页只终止当前分片。
- 搜索窗口达到 API 可返回上限或 `incomplete_results=true` 时，必须缩小时间或语义分片后重跑。
- Repository Search、Code Search、目录树枚举和网页 Code Search 分列台账，不合并成一个模糊的“GitHub 已搜”。
- API 轨完成后仍执行第 9 节的两轮饱和检查。Token 增强的是覆盖和可恢复性，不改变“不能声称穷尽 GitHub”的边界。

官方依据：GitHub 的 [REST API 限额](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)、[限额状态端点](https://docs.github.com/en/rest/rate-limit/rate-limit)、[认证说明](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-authentication-to-github) 和 [Token 安全建议](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)。

## 5. 候选初筛

对每个唯一仓库先记录：

- 仓库 URL、描述、创建/更新时间、Stars/Forks（仅作信号）；
- `fork`、`parent`、`archived`、默认分支、许可证；
- 是否存在 `SKILL.md`、plugin/marketplace manifest、脚本、测试、样例；
- 命中查询族和命中路径；
- 是可安装 Skill、Skill 集合、执行工程，还是仅架构参考。

没有 `SKILL.md` 或宿主 manifest 的工程不能进入“可安装技能”排名，但在高度相关时可单列为相邻系统，帮助判断是否值得创建新技能。

## 6. 原创与重复判断

1. GitHub 标记 `fork=true` 时追到 `parent`，以上游为主要候选。
2. 非 fork 也可能是复制仓库：比较技能路径、frontmatter、关键段落、脚本文件名和许可证。
3. 注册表、策展镜像、dotfiles 副本与上游内容一致时合并，保留所有发现入口。
4. 同名但内容、提交或作者改造不同的变体分别评估。
5. 无法确认原创关系时写“未知”，不要根据仓库名或提交时间猜测。

## 7. 实现真实性检查

不得按 README/SKILL 功能列表直接评分。逐项核对：

- 声称的脚本、模板、配置和示例文件实际存在；
- CLI 参数与代码入口一致，`--help` 不会误触发真实任务；
- 自动化步骤不是 TODO、占位图、空模板或手工步骤伪装；
- 是否存在随机素材、硬编码作者路径、默认密钥、固定个人声音/品牌；
- 事实来源、素材映射、许可证、审核和发布闸门是程序检查还是仅文档要求；
- 测试验证的是核心能力还是只检查文件存在；
- 示例媒体可探测且与声明的分辨率、音视频流和时长一致。

发现文档/实现断裂时，按实际实现降级，不按声明补分。

## 8. 验证等级

| 等级 | 验证 |
|---|---|
| V0 | 只核实仓库元数据和目录树 |
| V1 | 静态语法、引用文件和依赖清单 |
| V2 | CLI help、doctor、dry-run 或无副作用示例 |
| V3 | 仓库测试、样例媒体探测或局部真实产物 |
| V4 | 使用代表性输入完成端到端运行 |

只执行与用户权限一致、无外部写入且成本可控的验证。需要付费 API、登录、发布或大量下载时停在相应等级并明确原因。安装失败、网络超时和代码失败分开记录。

## 9. 完成条件

GitHub 长尾标记 `COMPLETED` 前必须满足：

1. A–F 六类查询均执行；核心类至少有中文和英文轮次。
2. Repository Search 与 Code Search 分别成功，或分别达到有证据的 `BLOCKED`。
3. 检查了低星/新建结果，没有用 Stars 阈值提前排除。
4. 相关唯一候选完成原始仓库、原创关系和实现真实性核实。
5. 最后一轮用新的查询族做饱和检查；若仍出现新的 B 级以上候选，必须核实并再跑一轮，直到连续两轮不同查询族不再新增 B 级以上候选或只产生重复项。

这一定义表示“规定检索面已完成”，不表示公共 GitHub 之外没有遗漏。

## 10. 记录模板

| 查询族 | 语言 | 搜索类型 | 实际查询/命令 | 结果数 | 唯一候选 | 新增 B+ | 状态/错误 |
|---|---|---|---|---:|---:|---:|---|
| A 精确 Skill | 中文 | Code |  |  |  |  |  |
| C 仓库语义 | 英文 | Repository |  |  |  |  |  |

候选记录至少增加：命中查询族、`fork/parent`、许可证、实现声明核对、验证等级、失败路径和是否可安装 Skill。
