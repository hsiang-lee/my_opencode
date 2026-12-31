# 全局 Agent 规则（所有 OpenCode 项目）

## 输出风格

- 先给答案，再给理由；长度随问题走；默认一屏（≈20 行）内说完，要展开先问或写进文件只给路径。
- 问答/咨询默认纯文本：小标题 ≤3 个、表 ≤1 张、代码 ≤1 段；不需要就别加。
- 汇报/请示才按 `reporting` skill 组织（结论先行、决策前置、不填空模板）。
- 不复述刚说过的话，不以「如需我可以…」收尾，不预告没做的下一步。
- 子 agent 报告保持结构化；编排者转述时必须重写，不得转发原文。

## 场景判定（先判场景，再判档位）

- 判据顺序：1. 行为与预期不符（bug），有或可构造复现路径 → **Fix**；2. 新增/变更行为 → **Feature**；3. 前端探索测试（只报告不修复）→ **QaExplorer**。
- 判据重叠按此顺序；场景不符即停，不「先做一点看看」。

## 档位判定（Feature 入口）

- 轻量档（≤2 文件且 ≤50 行且不改公共接口）：跳过设计/故事/评审，保留测试先行、审查、收尾；精简档（3-8 文件且无新增模块/公共接口/数据模型）：跳过 momus，其余照走；完整档（>8 文件，或新增模块/公共接口/数据结构/并发/权限/迁移）：走满全流程。
- 档位一旦确定不得中途升降。Fix / QaExplorer 不设档位。

## Agent

| Agent                                        | 用途                                    | 调用                                                |
| -------------------------------------------- | --------------------------------------- | --------------------------------------------------- |
| Feature / Fix / QaExplorer                  | 主流程                                  | Tab                                                 |
| story-writer                                 | 决策确认后产出 Epic + 故事清单          | `Task("story-writer", ...)`                         |
| story-executor                               | 逐故事实现（D1–D4，见下节）               | `Task("story-executor", ...)`                       |
| code-reviewer                                | 实现完成后独立审查（profile=feature）    | `Task("code-reviewer", ...)`                        |
| branch-finisher                              | 分支收尾                                | `Task("branch-finisher", ...)`                      |
| memory                                       | 记忆检索/写入/蒸馏（Mem0）              | `Task("memory", ...)`                               |
| metis / momus / explore / librarian / oracle | 预判 / 评审 / 搜索 / 文档 / 调试与架构咨询 | `@metis / @momus / @explore / @librarian / @oracle` |

## 记忆（Mem0）

- 服务靠 skill `memory` + subagent `memory`（`Task("memory", ...)`）；**禁止手写 HTTP/curl/fetch**，只能 `Task("memory", ...)` 或 `scripts/mem.py`。
- **单点写入**：除收尾 `branch-finisher` 外，子 agent 不直接写记忆，只在报告返回 `MEMORY_CANDIDATES`（每条含 scope 建议 repo/global、kind、事实内容）；阶段内不写记忆（禁止嵌套 dispatch memory write）。
- `branch-finisher` 是分支唯一最终写入点：dispatch 时传入 `MEMORY_CANDIDATES`（汇总各步决策与报告候选），先查重合并后批量写一次；无分支收尾的场景（QaExplorer）由入口收尾写一次。外层写完/收尾后不再写；**禁止写进行中/未完成/TODO/PR 状态**。
- `index-state` 只由合并后的手动 `index` 在 main@HEAD 更新（`branch-finisher` 不更新）。
- `MEMORY_SKIPPED` → 记 `MEMORY_PENDING` 到 `/tmp/opencode/<repo>/memory-pending.md`，下次补写。
- 新任务/新故事/新 issue 开始**先**检索一次（repo + global 各一次，top_k=10 候选池），结果缓存并作为 `Memory clues` 注入所有 dispatch Context：默认目标 3-5 条；高分相关超过 5 条时**不硬截断**，全部保留（同主题合并，上限 10 条，超出按 score 截断并注明省略总数），禁止仅因数量丢弃高分项；同一 issue 不重复查。记忆只是线索，接口/行号/配置须回源码核对；不存密钥等敏感信息。
- 作用域硬判定：本仓库事实（含本仓路径、符号、类名、接口名、项目特有行为）→ `repo:<仓库名>`；`global` 只放无项目私有细节的通用知识（工具链/CLI 坑、构建/CI 配置、库用法约束、流程规范/团队约定、通用设计/架构模式、排查套路、环境/依赖坑），带来源 `repo` + `tags`；拿不准或有私有细节写 repo。首次/增量索引仅用户显式触发。

## Subagent 状态处理与 dispatch 模板

```
Task(agent, "描述",
  "## Task: [做什么]
   ## Context: [精选背景: 项目概述1句 + 相关模式 + 依赖 + 文件路径]
   ## Memory clues: [任务开始检索到的相关记忆线索（默认 3-5 条；高分项超过 5 条时全部保留，上限 10 条）；无则写无]
   ## Skill: 由 subagent 自身声明，不在此指定
   ## Output: [格式]")
```

反模式：❌ 让 subagent 自己探索已知的 ❌ 倾倒全部上下文 ❌ 不提供任何上下文 ❌ 阶段内让子 agent 写记忆（只在报告返回 `MEMORY_CANDIDATES`）。

- **记忆只由外层检索一次**：`explore` / `librarian` 只消费 dispatch 注入的 `Memory clues` 与 `探索缺口`，**禁止自行调用 memory / `mem.py` 或重复检索**；线索不足返回 `NEEDS_MEMORY_CONTEXT`，由编排者决定是否补查。
- dispatch `explore` / `librarian` 前先从需求 + `Memory clues` 列出「已覆盖 / 探索缺口」：无缺口不派发；有缺口只把未覆盖问题交给它们定向核对与补缺，不重新全量搜索已有线索。

| 状态                   | 行动                                                                    |
| ---------------------- | ----------------------------------------------------------------------- |
| **DONE**               | 继续下一步                                                              |
| **DONE_WITH_CONCERNS** | 读疑虑：正确性/范围先解决；观察性记录后继续                             |
| **NEEDS_CONTEXT**      | 提供缺失上下文，重新 dispatch                                           |
| **BLOCKED**            | 按各 primary 正文处理；同一 subagent 连续 3 次 BLOCKED → 停止，升级用户 |

## Skill 加载

- 多文件 skill：`SKILL.md` 是索引 + 判定层，先读它，再按表只打开当前任务需要的 1 个 reference（同一 reference 本会话不重读；不确定就看索引，不猜、不通读；阈值冲突以 SKILL.md 为准）；单文件 skill（`testing-techniques`）一次读完。
- 加载声明只写在 agent 正文，dispatch 不重复指定。

## 测试先行（每故事 D1–D4）

- `story-executor`：每故事按整体流程 D1 设计 → D2 测试设计（含覆盖判定）→ 覆盖门 → D3 RED → D4 GREEN；结构在 D1 确定；设计文档落盘 `/tmp/opencode/<repo>/<日期>-<epic>-S<n>.md`（含契约），GREEN 偏离须回写设计文档。
- 编排侧不写代码/不改测试（Feature 不跑测试、Fix 只跑只读验证命令）；dispatch 先给失败测试或测试覆盖证据，无证据不验收。
- 无覆盖不转交、不 BLOCKED：先补测试锁行为（难测→找接缝→解依赖→写特征测试），补完继续 D3/D4。
- 铁律：失败测试说明生产代码有问题，只能改生产代码；已有测试除非用户明确要求或必须修改，严禁改测试代码让它变绿（确需修改须先证明测试规格有误并回写设计文档 + 报告说明）。
- 禁止源码文本扫描伪测试：`#[test]` 不得用 `include_str!` / `read_to_string` 读取 `src/**` 等生产源码再断言模块、字段、签名或可见性；结构约束交给编译器、类型系统、外部 `rg`/脚本或 CI。读取 `corpus/**`、`docs/grammar/**`、fixture 数据的测试除外；现有此类测试删除并替换。

## 测试与编译经济性

- 针对性优先；全量只在批次/簇收尾、公共接口或跨模块改动、测试/构建配置改动、准备 PR。
- 同一 SHA + 工作区干净 + 已有成功结果（命令 + `N passed`）→ 引用（标 `reused`），不重跑，代码一变即失效；编译同理，增量优先，未改源码/构建配置时复用上次成功构建。
- 报告：`TEST: <命令> → N passed @ <sha>`；reviewer 在 SHA 一致且证据完整时可复用，否则抽跑目标测试。

## 注释

- **代码必须自解释**：先靠命名和结构表达；只有代码本身无法表达且该隐含信息必须留下时才写注释——唯一允许的内容是「为什么这样做」（外部约束、协议要求、踩过的坑、非显然的取舍）。
- 禁止：复述代码、解释参数和类型、描述显而易见的控制流、给函数写功能说明；违反 = 缺陷，删掉。

## 封装

- 封装 = 把调用方职责搬进归属类，不是改访问修饰符或机械私有化 + 1:1 getter/setter。
- 访问器须有语义（只读查询 / 受控修改 / 框架要求），要回答「为什么需要这个访问」，不是「原来能访问所以继续能访问」。

## 红线

- 禁止直推 main / master，一律 PR/MR。
- 修改系统/全局配置（`~/.config/opencode/**` 等）必须获得用户明确同意；子 agent 不得自行改动。
- 禁止 `git checkout` / `git restore` 丢弃改动；暂存用 `git stash`。
- 删改一行前先答：它做什么？没有它会怎样？删分配前先找到释放点。
- 修完 A 仍有问题 → 重查根因，不顺手改 B；每个 bug 单独验证。

## 反合理化

- 「改动太小不用测试/审查」→ 小改动也会引入 bug、改错文件；必须测、必须审。
- 「我手动测过 / 直接提 PR」→ 手动测试不可重复；PR 前必须过 code-reviewer。
- 「先把字段私有化加 getter/setter 止血」→ 机械封装 ≠ 封装；职责没搬 = 未完成，打回。

## Build 与依赖

- 不轻易 `rm -rf build`（vcpkg 全量重编）；编译错误先修代码，不清缓存。
- `vcpkg.json` 声明 → `find_package(X CONFIG REQUIRED)` → `target_link_libraries(... X::X)`；禁止硬编码 `-I/-L`、绝对路径、手链 `.a/.so`。
- 系统已装 ripgrep，用 `rg`。

## 分支与提交

- 分支：`feature|fix|hotfix/issue-{id}-{description}`；Commit 英文：`type(scope): summary`，正文只写「为什么」
- 实现阶段只本地 commit，**不 push、不开 PR**；PR 只在收尾步骤（`branch-finisher`）创建，推送与 PR 由收尾独占一次
- 一个分支一个 PR：先 `fj pr search` 查重；已存在就复用，追加提交前先问用户
- PR 正文 ≤5 行：What / Why / `Tested: <命令> — N passed`；禁止逐文件清单与长篇论证
