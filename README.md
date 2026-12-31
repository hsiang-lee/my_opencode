# Feature / Fix / QaExplorer — OpenCode 代码工作流系统

## 概述

为 OpenCode 设计的三场景工作流 Agent 系统：先判场景，再判档位，纪律不随规模下降。

**3 个 Primary Agent，用户 Tab 切换选择：**

- **Feature** — 行为变更：设计 → 用户故事 → 评审 → 测试先行 → 审查 → 收尾（分轻量/精简/完整档）
- **Fix** — bug：复现 → 根因 → 覆盖分叉 → 修复 → 审查 → 收尾（不设档位）
- **QaExplorer** — 前端探索测试：生成/执行用例，产出证据化 finding 报告（只报告，不修复）

**核心设计：Agent 不做意图猜测，用户选场景；档位由机械阈值判定，不凭感觉；无测试不是独立场景（见下文 Fix / story-executor）。**

## 场景判定

| 顺序 | 判据 | 场景 |
|------|------|------|
| 1 | 行为与预期不符（bug），有或可构造复现路径 | Fix |
| 2 | 新增/变更行为 | Feature |
| 3 | 前端探索测试 | QaExplorer |

### 档位（Feature 入口）

| 档位 | 判据 | 效果 |
|------|------|------|
| 轻量档 | ≤2 文件且 ≤50 行且不改公共接口 | 跳过设计与故事，保留测试先行、审查、收尾 |
| 精简档 | 3-8 文件且无新增模块/公共接口/数据模型 | 跳过 momus，其余照走 |
| 完整档 | >8 文件，或新增模块/公共接口/数据结构/并发/权限/迁移 | 走满全流程 |

## 架构

```
Tab 切换:

  Fix (bug)        Feature (行为)                   QaExplorer
  5 步             6 步 / 精简5步 / 轻量3步          探索测试
     │                    │                            │
     └────────────────────┴──── shared subagents ──────┘
```

### 共享 Subagent

| Agent | 功能 |
|-------|------|
| story-writer | 用户故事：Epic 契约 + [story]/[enabler] + AC + 批次标注，不写结构设计 |
| story-executor | 逐故事 D1 设计 → D2 测试设计（含覆盖判定）→ 覆盖门 → D3 RED → D4 GREEN + 批次单 commit；待写或修改的代码必须有测试覆盖（无覆盖自己补，不转交不阻塞） |
| code-reviewer | 按批次 SHA 区间审查：假测试 + 设计文档对照 + 清洁度 |
| branch-finisher | 分支收尾 |
| memory | Mem0 记忆检索/写入/手动蒸馏索引（repo/global 作用域，失败降级不阻塞）；写入单点：branch-finisher 收 `MEMORY_CANDIDATES` 查重合并后批量写一次（无分支的 QaExplorer 收尾写一次） |
| explore / librarian | 代码库搜索 / 外部研究 |
| metis / momus | 场景与档位预判 / 故事评审（含 AC 映射与契约完整性） |
| oracle | 战略咨询 |

所有 agent 模型统一通过 `opencode.json` 或各文件 frontmatter 配置。

### Skill

| Skill | 消费者 | 内容 |
|-------|--------|------|
| brainstorm | Feature Step 1（唯一加载方） | 设计探索：开放提问 + 复述确认、方案对比、决策清单输出（契约 + 关键选择，无结构设计）；完整档定稿前 Builder Check |
| design | Feature Step 1, code-reviewer, story-executor（每故事常驻） | 索引层（决策顺序 / YAGNI 闸门 / 自检）+ references/（GRASP 9、SOLID+包原则、DbC、GoF 23、分析模型 UML）按需读 |
| testing-techniques | story-executor, code-reviewer | 单文件：假测试判级表 + 四属性 + AAA/命名/边界/参数化 + 替身 + 夹具 |
| reporting | Feature, Fix, QaExplorer, branch-finisher | 面向人类的汇报/请示：结论先行、决策前置、不填空模板；禁止转发子 agent 内部报告 |
| functional | code-reviewer, story-executor | 索引层（范式选型 / 反 FP 闸门 / 评审 16 项）+ references/（构建块 C++&Rust、FP↔OO、错误处理、性能）按需读 |
| gdb | Fix（根因是崩溃 / 内存破坏时） | GDB 调试：崩溃分析、运行时变量、core dump |
| onnx | 按需（解析 / 理解 .onnx 模型） | `onnx_describe.py` 结构转文本 + 深挖配方（算子直方图、子图、动态维、权重） |
| memory | 全流程（经 memory subagent） | Mem0 记忆：repo/global 作用域与 metadata 约定 + `scripts/mem.py`（search/add/list/graph/delete，写锁与失败降级） |
| init-deep / forge-cli / issue-master / writing-skills / vcpkg | 按需 | 见各自 SKILL.md |

### 新旧对照

| 旧 | 新 |
|----|----|
| Forge | Feature |
| Trace | Fix |
| Patch | Feature 轻量档（小改下沉为档位） |

## 安装

1. 安装 Agent 文件：
   ```bash
   cp agents/*.md ~/.config/opencode/agents/
   ```
2. 安装 Skill 文件：
   ```bash
   cp -r skills/* ~/.config/opencode/skills/
   ```
3. 更新 AGENTS.md：把本仓库的 `AGENTS.md` 合并进 `~/.config/opencode/AGENTS.md`。
4. 生效：重启 OpenCode 或新开会话。
5. 运行期配置（必需）：`experimental.subagent_depth` 默认 `1`，但本工作流需要 **primary → story-executor(depth 1) → oracle(depth 2)**；缺此项时 story-executor 咨询 oracle 报：
   ```
   Subagent depth limit reached (1)
   ```
   `install.sh` 第 6 步会把 `subagent_depth: 2` **合并**进 `~/.config/opencode/opencode.json`（保留其它配置）；手工安装则自行加：
   ```jsonc
   {
     "experimental": { "subagent_depth": 2 }
   }
   ```

## 使用

- **Fix (bug)**：Tab 切 Fix，给复现步骤。根因调查后判定覆盖：有测试 → story-executor 按 D3/D4 修复；无测试 → Fix 自补安全网（能直接写测试就直接补；难测则找接缝 → 解依赖 → 写特征测试），补完继续修复。
- **Feature (行为变更)**：Tab 切 Feature，描述功能；按上表定档位后进入对应流程。Step 2 有跳过判定门：issue 本身已有明确可验证 AC、范围单一、契约/非目标已锁定时直接跳过 story-writer（需求来源 = issue + Step 1 决策）。
- **QaExplorer (前端探索测试)**：提供目标 URL 与环境名（必须非生产），产出写入 `docs/qa/`。

### 约定

- **记忆单点写入**：子 agent 不直写，只在报告返回 `MEMORY_CANDIDATES`（scope 建议 / kind / 事实）；branch-finisher 收候选查重合并后批量写一次（QaExplorer 无分支，收尾写一次）。不写未完成/TODO/PR 状态；`index-state` 只由手动 `index` 在 main@HEAD 更新；`MEMORY_SKIPPED` 记 `MEMORY_PENDING` 待下次补写。
- **自主决策阈值**：档位、分支、命名、机械拆分、清理、follow-up issue 创建等直接决定并汇报；只有架构方向、范围扩张、用户指导项才停下询问。标记 waiting for user guidance 的 issue 直接跳过。
- **全局配置边界**：修改 `~/.config/opencode/**` 等系统/全局配置须用户明确同意；子 agent 不得自行改动。

## 文件结构

```
~/.config/opencode/
├── agents/
│   ├── Feature.md        # Primary: 行为变更（轻量/精简/完整档）
│   ├── Fix.md            # Primary: bug 修复
│   ├── QaExplorer.md    # Primary: 前端探索测试
│   ├── story-writer.md
│   ├── story-executor.md
│   ├── code-reviewer.md
│   ├── branch-finisher.md
│   ├── explore.md
│   ├── librarian.md
│   ├── metis.md
│   ├── momus.md
│   ├── memory.md
│   └── oracle.md
├── skills/
│   ├── brainstorm/SKILL.md
│   ├── design/SKILL.md + references/*.md
│   ├── testing-techniques/SKILL.md
│   ├── reporting/SKILL.md
│   ├── functional/SKILL.md + references/*.md
│   ├── memory/SKILL.md + scripts/mem.py
│   └── ...（gdb / init-deep / forge-cli / issue-master / vcpkg / writing-skills）
├── opencode.json        # experimental.subagent_depth = 2（story-executor → oracle 必需）
└── AGENTS.md
```

### 项目内产物

| 路径 | 产出者 | 内容 |
|------|--------|------|
| `docs/stories/YYYY-MM-DD-<epic>.md` | story-writer | Epic 契约表 + `[story]` / `[enabler]` 故事清单 + 批次标注 |
| `docs/qa/`、`docs/qa-findings/` | QaExplorer | 用例表与探索结果 |
