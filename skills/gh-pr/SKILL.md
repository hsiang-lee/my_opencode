---
name: gh-pr
description: Use when creating Forgejo pull requests via fj CLI, checking PR status, or updating PR metadata.
---

# Forgejo Pull Request — fj 命令

`fj` = forgejo-cli。以下语法已按本机 `fj v0.7.0` 的 `--help` 核对；未列出的子命令先用 `fj <cmd> --help` 确认，不猜参数。

## 前置门禁（全部满足才允许创建）

只在**分支收尾阶段**（`branch-finisher`）使用；实现中途不推送、不建 PR。

- `git status --porcelain` 非空 → 拒绝：工作没做完，先提交或先处理
- `fj pr search` 已有 PR → 复用现有链接，**不重复创建**
- 一个分支只允许一个 PR；要向已有 PR 追加提交，先问用户

## 创建标准

一条 `fj pr create` 命令完成创建；**非交互必须传 `--body`**，否则会打开编辑器：

```bash
fj pr create "<title>" --body "<What / Why / Tested>" --head <branch> --base <base>
```

- title 为位置参数；`--repo owner/name` 或 `fj pr -R <remote> ...` 指定仓库
- 正文沿用 ≤5 行模板：

```
## What
[1-2 行：改了什么]

## Why
[1 行：为什么改]

Tested: <命令> — N passed
```

**禁止**：逐文件清单、复述 diff、长篇背景、设计论证。
**理由**：长 PR 描述没人看，等于没写。细节让 reviewer 看 diff。
需要关联 issue 时，在正文末行加 `Closes #<id>`（仍计入 5 行）。

## 常用命令（已核对 `fj v0.7.0`）

| 操作 | 命令 |
|------|------|
| 创建 PR | `fj pr create "<title>" --body "<body>" --head <branch> --base <base>` |
| 查看列表 | `fj pr search [QUERY] [--state open\|closed\|all]` |
| 查看详情 | `fj pr view <n>` |
| 浏览器打开 | `fj pr browse <n>` |
| 编辑正文 | `fj pr edit <n> body "<new body>"` |
| 编辑标签 | `fj pr edit <n> labels --add <label>` |
| 合并 PR | `fj pr merge <n> --method squash --delete` |
| 关闭 PR | `fj pr close <n>` |
| 认证 | `fj auth login` / `fj auth add-token [TOKEN]`（无 token 环境变量；TOKEN 省略则从 stdin 读） |

reviewer / assignee 等子命令（`fj pr review`、`fj pr assign`）存在，具体参数未逐一核对，使用前先跑 `--help`。

## 常见错误

| 错误 | 原因 | 解决 |
|------|------|------|
| 认证失败 | 未登录或 token 失效 | `fj auth login` 或 `fj auth add-token` |
| PR 已存在 | 重复创建 | `fj pr search` 查看已有 |
| 打开编辑器卡住 | 未传 `--body` | 非交互场景必须传 `--body` |
| 仓库不对 | 当前目录无 remote 或未指定 | 加 `--repo owner/name` 或 `-R/--remote` |
