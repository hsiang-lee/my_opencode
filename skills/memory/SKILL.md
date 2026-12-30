---
name: memory
description: Use when starting a task/story, wrapping up a phase, or retrieving/persisting project facts and cross-repo lessons via the Mem0 service (http://192.168.120.144:8765) — scope repo vs global, metadata conventions, search/add/list/graph/delete, manual distillation index.
---

# Memory — Mem0 记忆系统

服务地址 `http://192.168.120.144:8765`，内网无鉴权；**禁止写入密钥、token、密码等敏感信息**。
统一用本目录 `scripts/mem.py` 调用，不手写 curl / JSON：
```bash
python3 skills/memory/scripts/mem.py <command> ...
```
`MEM0_URL` 环境变量可覆盖默认地址；search ~1s，add 5-8s；add/delete 自动加串行写锁。

## 作用域（二选一）

| scope | user_id | 存什么 |
|---|---|---|
| `repo` | `repo:<仓库根目录名>` | 只对当前仓库/项目成立的事实：具体文件路径、接口/类名、本仓构建/测试命令、模块结构、本仓账号/端口/决策与坑 |
| `global` | `global` | 凡是**跨仓库仍可复用、值得记住**的知识都写 global（metadata 带来源 `repo` + `tags`）：工具链/CLI 坑、构建/CI 配置、框架/库用法约束、流程规范/团队约定、通用设计模式与架构经验、通用排查套路、环境/依赖坑 |

- 拿不准是否通用、或含项目隐私细节 → 写 `repo`；`global` 不放仓库私有路径/接口/密钥。
- global 经验来源可以是任意阶段（决策、实现、修复、审查、收尾），不限于收尾。

## Metadata 约定

字段：`repo` / `commit` / `branch` / `kind` / `paths` / `tags` / `source`

- `kind`：`architecture` | `build` | `api` | `pitfall` | `decision` | `index-state`
- `source`：`distill` | `task-end` | `code-review` | `decision` 等
- `index-state` 用 `infer=false`，并在 metadata 带 `last_commit=<HEAD SHA>`。

## 命令

| 命令 | 用途 |
|---|---|
| `health` | GET /health，打印 status/models 摘要；失败打印 `MEMORY_SKIPPED` 退出 0 |
| `search --query Q --repo <name> [--scope repo/global] [--kind K] [--tag T] [--top-k 5] [--threshold 0.35]` | 语义检索；输出 `score \| kind \| paths \| memory \| updated_at`，限 top_k 条 |
| `add --scope repo/global --repo <name> --kind K --source S [--commit C] [--branch B] [--paths a,b] [--tags x,y] [--infer true/false] [--message TEXT]` | 写入一条事实（省略 `--message` 从 stdin 读）；打印 event/id/memory |
| `list --repo <name> [--scope repo/global] [--kind K] [--top-k 100]` | 列出记忆 |
| `graph --repo <name> [--scope repo/global]` | 图谱关系 |
| `delete --id ID` | 删除一条记忆 |

## 读（检索）

- 新任务 / 新故事开始时查一次，默认 `top_k=5`、`threshold=0.3-0.4`；同一任务缓存结果，不重复查。
- 命中只作**线索**：接口签名、行号、配置、命令须回源码或实际执行核对。

## 写（沉淀）

- 阶段收尾批量写**一条** `messages`：自然语言事实，`infer=true` 由服务端去重；单条 ≤512 token；只写结论与路径，不灌原文/大段日志。
- 写前先 search/list 查重：已有内容跳过，只写新增/未写部分。
- `index-state` 用 `infer=false`，并写 `last_commit=HEAD`。
- 仓库内事实 → `repo`；所有写入点发现通用经验（跨仓库可复用的坑/规范/模式/工具经验）都写 `global`（带来源 repo/tags），不限于收尾阶段；拿不准写 `repo`。

## 失败降级（硬规则）

- 可先 `health`；遇 502/503/超时/网络错误，脚本自动重试 1-2 次（指数退避 1s/2s）。
- 仍失败打印 `MEMORY_SKIPPED: <原因>` 并退出 0 —— **跳过记忆，绝不阻塞主任务**，不死磕重试。

## 手动蒸馏索引（仅用户显式触发，不自动导入）

1. **首次**：按模块蒸馏每模块 5-15 条短事实 + 写 `index-state`（`infer=false`，`last_commit=HEAD`）。
2. **增量**：读 `index-state` 的 `last_commit`，`git diff --name-only <last_commit>..HEAD` 找出变更模块，只重蒸馏这些模块，再更新 `index-state` 的 `last_commit=HEAD`（`infer=false`）。
3. 蒸馏产物为自然语言短事实；不灌原文，不改代码，不写敏感信息。
