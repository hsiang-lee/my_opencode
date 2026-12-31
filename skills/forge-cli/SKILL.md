---
name: forge-cli
description: 代码托管平台命令行工具通用技能（PR/MR、issue、CI 等）
---

# 代码托管平台 CLI — 通用技能

## 平台识别与 CLI 选择
按 `git remote -v` 判断托管平台，选对应 CLI：

| 平台 | CLI | 说明 |
|------|-----|------|
| Forgejo | `fj` | forgejo-cli；本仓库默认平台，示例见下文 |
| GitLab | `glab` | GitLab CLI；配置与命令见「GitLab 参考」 |
| GitHub | `gh` | GitHub CLI |

## 通用前置门禁（全部满足才允许创建 PR/MR）
只在**分支收尾阶段**（`branch-finisher`）使用；实现中途不推送、不建 PR/MR。

- `git status --porcelain` 非空 → 拒绝：工作没做完，先提交或先处理
- 先查重已有 PR/MR（`fj pr search` / `glab mr list` / `gh pr list --head <branch>`）→ 复用现有链接，**不重复创建**
- 一个分支只允许一个 PR/MR；要向已有 PR/MR 追加提交，先问用户

## PR/MR 描述模板（≤5 行正文，通用）
正文沿用 ≤5 行模板：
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

---

## Forgejo 详细示例（`fj`）

`fj` = forgejo-cli。以下语法已按本机 `fj v0.7.0` 的 `--help` 核对；未列出的子命令先用 `fj <cmd> --help` 确认，不猜参数。

### 创建标准
一条 `fj pr create` 命令完成创建；**非交互必须传 `--body`**，否则会打开编辑器：
```bash
fj pr create "<title>" --body "<What / Why / Tested>" --head <branch> --base <base>
```
- title 为位置参数；`--repo owner/name` 或 `fj pr -R <remote> ...` 指定仓库
- 正文遵循上方 ≤5 行 PR 描述模板

### 常用命令（已核对 `fj v0.7.0`）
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

`fj pr review`、`fj pr assign` 存在，参数用前先 `--help`。

### 常见错误
| 错误 | 原因 | 解决 |
|------|------|------|
| 认证失败 | 未登录或 token 失效 | `fj auth login` 或 `fj auth add-token` |

---

## GitLab 参考（`glab`）

### 配置
```bash
# 设置跳过 TLS 验证 (内部 GitLab 实例)
glab config set -h addev.bicv.com skip_tls_verify true
# 设置 git 协议
glab config set -h addev.bicv.com git_protocol ssh
# 设置 API 协议
glab config set -h addev.bicv.com api_protocol https
```

### 认证
```bash
# 使用 token 认证
echo "YOUR_TOKEN" | glab auth login --hostname addev.bicv.com --stdin
# 查看认证状态
glab auth status
```
> **Token 要求**: 需要 `api` 和 `write_repository` 权限
> **生成 Token**: https://addev.bicv.com/-/profile/personal_access_tokens?scopes=api,write_repository

### 常用命令

#### Merge Request
```bash
# 创建 MR
glab mr create \
  --title "feat: add new feature" \
  --description "## Summary
- Description of changes

## Test Plan
- How to test" \
  --target-branch main \
  --source-branch feature/my-feature \
  --yes
# 查看 MR 列表 / 详情 / 检查状态 / 合并 / 关闭
glab mr list
glab mr view <mr-number>
glab mr checks <mr-number>
glab mr merge <mr-number>
glab mr close <mr-number>
```

#### Issue
```bash
# 创建 Issue
glab issue create \
  --title "Bug: something broken" \
  --description "## Description
Steps to reproduce..." \
  --label "bug"
# 查看 Issue 列表 / 关闭 Issue
glab issue list
glab issue close <issue-number>
```

#### Pipeline
```bash
# 查看 Pipeline 列表 / 详情 / 下载 artifacts
glab pipeline list
glab pipeline view <pipeline-id>
glab pipeline ci artifacts <pipeline-id>
```

#### Release
```bash
# 创建 Release
glab release create v1.0.0 \
  --name "Release v1.0.0" \
  --description "## Changes
- Feature A
- Bug fix B" \
  --assets-file CHANGELOG.md
```

### 环境变量
| 变量 | 说明 |
|------|------|
| `GITLAB_TOKEN` | 认证 token (优先于配置文件) |
| `CI_SERVER_URL` | GitLab 实例 URL |

### Troubleshooting
| 问题 | 解决 |
|------|------|
| `tls: failed to verify certificate` | `glab config set -h <host> skip_tls_verify true` |
| `not authenticated` | `echo "TOKEN" \| glab auth login --hostname <host> --stdin` |
| `none of the git remotes point to known GitLab host` | 先配置 host: `glab config set -h <host> api_protocol https` |

### 参考文档
- [glab 官方文档](https://glab.readthedocs.io/)
- [GitLab Personal Access Tokens](https://docs.gitlab.com/ee/user/profile/personal_access_tokens.html)
