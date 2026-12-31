---
name: memory
description: Use when starting a task/story, wrapping up a phase, or retrieving/persisting project facts and cross-repo lessons via the Mem0 service (http://192.168.120.144:8765) — scope repo vs global, metadata conventions, search/add/list/graph/delete, manual distillation index.
---

# Memory — Mem0 记忆系统

服务地址 `http://192.168.120.144:8765`，内网无鉴权；**禁止写入密钥、token、密码等敏感信息**。
统一用本目录 `scripts/mem.py` 调用，**禁止手写 HTTP / curl / fetch 直接请求**；只能 `Task("memory", ...)` 或 `mem.py`：
```bash
python3 skills/memory/scripts/mem.py <command> ...
```
`MEM0_URL` 环境变量可覆盖默认地址；search ~1s，add 5-8s；add/delete 自动加串行写锁。

## 写入责任（单点写入）

- **唯一写入口**：收尾阶段（`branch-finisher`；无分支流程为 `QaExplorer` 收尾）统一写入候选事实。
- 其他子 agent（story-executor、code-reviewer 等）只在报告中给出候选事实，**不直接写**，也别多阶段各自直写。
- `global` 经验来源不限阶段（决策、实现、修复、审查、收尾），但仍由收尾统一提交。

## 作用域（硬判定，二选一）

| scope | user_id | 存什么 |
|---|---|---|
| `repo` | `repo:<仓库根目录名>` | 只对当前仓库成立的事实：文件路径、符号/类名/接口名、项目特有行为/命令/配置、模块结构、账号/端口/决策与坑 |
| `global` | `global` | 仅限不含项目私有细节的可复用知识（metadata 带来源 `repo` + `tags`）：工具链/CLI 坑、构建/CI 配置、库用法约束、流程规范/团队约定、通用设计/架构模式、排查套路、环境/依赖坑 |

- **只要包含本仓路径、符号/类名/接口名、项目特有行为/命令/配置 → 一律 `repo`**。
- 拿不准或含项目隐私细节 → `repo`；`global` 不放仓库私有路径/接口/密钥。
- **自检例**：
  - `repo` ✅：`src/model.rs` 的 `tick_condition_handler` 负责…；本仓测试命令 `cargo test --workspace`；本仓用 `self.engine` 重借用避开…；本仓端口/账号约定。
  - `global` ✅：Cargo 在 X 情况下需…；Docker 构建缓存需…；Rust trait 对象与泛型取舍通用模式；流程规范/团队约定。
  - `global` ❌：任何带项目符号/路径/类名/接口名/issue 编号细节的内容（如 `self.engine` 重借用）→ 写 `repo`。

## Metadata 约定

字段：`repo` / `commit` / `branch` / `kind` / `paths` / `tags` / `source`

- `kind`：`architecture` | `build` | `api` | `pitfall` | `decision` | `index-state`
- `source`：`distill` | `task-end` | `code-review` | `decision` 等
- `index-state` 用 `infer=false`，metadata 带 `last_commit=<SHA>`；见下「index-state 时点」。

## 命令

| 命令 | 用途 |
|---|---|
| `health` | GET /health，打印 status/models 摘要；失败打印 `MEMORY_SKIPPED` 退出 0 |
| `search --query Q --repo <name> [--scope repo/global] [--kind K] [--tag T] [--top-k 10] [--threshold 0.35]` | 语义检索；输出 `score \| kind \| paths \| memory \| updated_at`，限 top_k 条 |
| `add --scope repo/global --repo <name> --kind K --source S [--commit C] [--branch B] [--paths a,b] [--tags x,y] [--infer true/false] [--message TEXT]` | 写入一条事实（省略 `--message` 从 stdin 读）；打印 event/id/memory |
| `list --repo <name> [--scope repo/global] [--kind K] [--top-k 100]` | 列出记忆（含 id/内容） |
| `graph --repo <name> [--scope repo/global]` | 图谱关系 |
| `delete --id ID` | 删除一条记忆 |

## 读（检索）

- 新任务 / 新故事开始时查一次，默认 `top_k=10`（候选池，避免只取 5 条漏掉相关项）、`threshold=0.3-0.4`；注入/摘要默认取最相关 3-5 条，高分项超过 5 条时全部保留（同主题合并，上限 10 条，超出按 score 截断并注明省略总数），禁止仅因数量丢弃高分项；同一任务缓存结果，不重复查。
- 写前查重可用 `search top_k=20` 或 `list`（默认 100 条），不只看前 5 条。
- 命中只作**线索**：接口签名、行号、配置、命令须回源码或实际执行核对。

## 写（沉淀）

- **批次粒度**：一次写入一组同类短事实，按模块 5-15 条为上限；避免把单条事实切得过碎或逐条多次写。
- **`infer` 用法**：`infer=true` 用于自然语言事实批次（服务端抽取/去重/合并）；`infer=false` 用于需原样保留的精确条目（如 `index-state`、固定结构化决策/元数据）。
- **metadata 用实际值**：`commit` / `branch` 用写入时实际 `HEAD` 与分支名，不写猜测值。
- 阶段收尾批量写**一条** `messages`：自然语言短事实，单条 ≤512 token；只写结论与路径，不灌原文/大段日志。
- **禁止写临时状态**：进行中、未完成、TODO、PR/issue 状态、临时中间态一律不写。只写稳定结论/长期事实；状态类信息以 git/issue 为准。
- **写前查重 + 同事实合并**：先 `list`/`search` 同 scope（必要按 `kind`）查重：
  - 语义重复 → 跳过，输出 `skipped_existing`。
  - 新事实取代旧事实 → `list` 找到旧 id → `delete` 旧 → `add` 新（或 `infer=true` 走服务端 UPDATE）。
- 仓库内事实 → `repo`；通用经验 → `global`（带来源 repo/tags）；判定见「作用域硬判定」。

## 维护清理（按需 / 收尾定期）

1. 按 `scope`/`kind` `list`（必要时配合 `search`）。
2. 合并语义重复条目；删除过期、已失效、进行中/临时态条目。
3. 重写被取代的事实（delete 旧 → add 新）。
4. 如涉及蒸馏索引共用规则，更新 `index-state`（仅 main 上手动 index 或合并后更新）。

## index-state 时点

- `index-state` 只由手动 `index`（首次 / 增量）或合并后在 `main` 上更新，`last_commit=main@HEAD`。
- `branch-finisher` 收尾**不更新** `index-state`。
- 全局唯一：`list --scope repo --kind index-state` → `delete` 旧 → `add` 新（`infer=false`）。

## 失败降级（硬规则）与降级补写

- 可先 `health`；遇 502/503/超时/网络错误，脚本自动重试 1-2 次（指数退避 1s/2s）。
- 仍失败打印 `MEMORY_SKIPPED: <原因>` 并退出 0 —— **跳过记忆，绝不阻塞主任务**，不死磕重试。
- **降级补写**：`MEMORY_SKIPPED` 时把候选事实追加到 `/tmp/opencode/<repo>/memory-pending.md`，报告标 `MEMORY_PENDING`。
- 下次 `write` 成功路径先读取并 flush pending，成功后再清空该文件（失败保留）。

## 手动蒸馏索引（仅用户显式触发，不自动导入）

1. **首次**：按模块蒸馏每模块 5-15 条短事实 + 在 `main` 写 `index-state`（`infer=false`，`last_commit=main@HEAD`；唯一性见「index-state 时点」）。
2. **增量**：读 `index-state` 的 `last_commit`，`git diff --name-only <last_commit>..HEAD` 找出变更模块，只重蒸馏这些模块，在 `main` 更新 `index-state` 的 `last_commit=main@HEAD`（`infer=false`）。
3. 蒸馏产物为自然语言短事实；不灌原文，不改代码，不写敏感信息。
