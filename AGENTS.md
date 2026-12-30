# 全局 Agent 规则（所有 OpenCode 项目）

## 输出风格

- 先给答案，再给理由；长度随问题走；默认一屏（≈20 行）内说完，要展开先问或写进文件只给路径。
- 问答/咨询默认纯文本：小标题 ≤3 个、表 ≤1 张、代码 ≤1 段；不需要就别加。
- 汇报/请示才按 `reporting` skill 组织（结论先行、决策前置、不填空模板）。
- 不复述刚说过的话，不以「如需我可以…」收尾，不预告没做的下一步。
- 子 agent 报告保持结构化；编排者转述时必须重写，不得转发原文。

## 场景判定（先判场景，再判档位）

- 判据顺序：1. 行为与预期不符（bug），有或可构造复现路径 → **Fix**；2. 新增/变更行为 → **Feature**；3. 前端探索测试（只报告不修复）→ **qa-executor**。
- 判据重叠按此顺序；场景不符即停，不「先做一点看看」。

## 档位判定（Feature 入口）

- 轻量档（≤2 文件且 ≤50 行且不改公共接口）：跳过设计/故事/评审，保留 TDD、审查、收尾；精简档（3-8 文件且无新增模块/公共接口/数据模型）：跳过 momus，其余照走；完整档（>8 文件，或新增模块/公共接口/数据结构/并发/权限/迁移）：走满全流程。
- 档位一旦确定不得中途升降。Fix / qa-executor 不设档位。

## Agent

| Agent                                        | 用途                                    | 调用                                                |
| -------------------------------------------- | --------------------------------------- | --------------------------------------------------- |
| Feature / Fix / qa-executor                  | 主流程                                  | Tab                                                 |
| story-writer                                 | 决策确认后产出 Epic + 故事清单          | `Task("story-writer", ...)`                         |
| story-executor                               | 逐故事实现（D1–D6，见 TDD 节）           | `Task("story-executor", ...)`                       |
| code-reviewer                                | 实现完成后独立审查（profile=feature）    | `Task("code-reviewer", ...)`                        |
| branch-finisher                              | 分支收尾                                | `Task("branch-finisher", ...)`                      |
| metis / momus / explore / librarian / oracle | 预判 / 评审 / 搜索 / 文档 / 调试与架构咨询 | `@metis / @momus / @explore / @librarian / @oracle` |

## Subagent 状态处理与 dispatch 模板

```
Task(agent, "描述",
  "## Task: [做什么]
   ## Context: [精选背景: 项目概述1句 + 相关模式 + 依赖 + 文件路径]
   ## Skill: 由 subagent 自身声明，不在此指定
   ## Output: [格式]")
```

反模式：❌ 让 subagent 自己探索已知的 ❌ 倾倒全部上下文 ❌ 不提供任何上下文。

| 状态                   | 行动                                                                    |
| ---------------------- | ----------------------------------------------------------------------- |
| **DONE**               | 继续下一步                                                              |
| **DONE_WITH_CONCERNS** | 读疑虑：正确性/范围先解决；观察性记录后继续                             |
| **NEEDS_CONTEXT**      | 提供缺失上下文，重新 dispatch                                           |
| **BLOCKED**            | 按各 primary 正文处理；同一 subagent 连续 3 次 BLOCKED → 停止，升级用户 |

## Skill 加载

- 多文件 skill：`SKILL.md` 是索引 + 判定层，先读它，再按表只打开当前任务需要的 1 个 reference（同一 reference 本会话不重读；不确定就看索引，不猜、不通读；阈值冲突以 SKILL.md 为准）；单文件 skill（`testing-techniques`）一次读完。
- 加载声明只写在 agent 正文，dispatch 不重复指定。

## TDD

- `story-executor`：每故事 D1 设计 → D2 反思 → D3 测试设计（含覆盖判定）→ D4 反思 → 覆盖门 → D5 RED → D6 GREEN；结构在 D1 确定；设计文档落盘 `/tmp/opencode/<repo>/<日期>-<epic>-S<n>.md`（含契约与 D2/D4 反思），GREEN 偏离须回写并重跑 D2。
- 编排侧不写代码/不改测试（Feature 不跑测试、Fix 只跑只读验证命令）；dispatch 先给失败测试或测试覆盖证据，无证据不验收。
- 无覆盖不转交、不 BLOCKED：先补测试锁行为（难测→找接缝→解依赖→写特征测试），补完继续 TDD。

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
