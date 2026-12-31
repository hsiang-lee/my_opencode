---
name: issue-master
description: Analyze requirements, split into vertical-sliced issues, create them on GitHub or GitLab.
license: MIT
compatibility: opencode
requires:
  - gh (for GitHub)
  - glab (for GitLab)
---

# Issue Master

## Vertical Slicing Rules
1. **User value per issue** - Each ships independently
2. **Small** - Target ½-1 day
3. **Independent** - No circular dependencies
4. **Testable** - Clear acceptance criteria
5. **One issue = one vertical story** - 混合清单（多个独立事项）必须拆成多个 issue，不得混在一个 issue

## Issue Template
```markdown
## Issue #{n}: {Short Title}
**Priority:** P0/P1/P2 | **Effort:** ½-2 days | **Depends on:** #{issues}

**User Story:**  
As a {user}, I want {goal}, so that {benefit}.

**Acceptance Criteria:**
- [ ] {Criterion 1}
- [ ] {Criterion 2}

**Description:**
{What to build}
```

## Workflow

### 1. Analyze Requirements
Understand: scope, users, success. Ask clarifying questions if vague.

### 2. Split Vertically
Foundation → Features → Polish. Each issue must ship alone.

### 3. Verify Against Current Main (mandatory before create)
- 路径、行号、测试名 / 测试计数必须与当前 main 真实一致
- AC 的可观察路径真实可达（禁止不可达路径 AC，如 #121 类问题）
- 标题格式干净：无多余引号 / 格式残留
- 需要等待用户指导的任务，打 label `waiting for user guidance`（或项目约定的等价 label），供编排器跳过

### 4. Detect Repo Type
```bash
# Check if GitHub or GitLab
git remote -v | head -1
# github.com → use gh
# gitlab.com or other → use glab
```

### 5. Create Issues
⚠️ **NEWLINE FIX:** Always use `--body "$(cat <<'EOF'...)"` (single quotes around EOF).

**GitHub:**
```bash
gh issue create \
  --title "Issue #{n}: {Title}" \
  --body "$(cat <<'EOF'
**Priority:** P0 | **Effort:** 1 day | **Depends on:** None

**User Story:**  
As a {user}, I want {goal}, so that {benefit}.

**Acceptance Criteria:**
- [ ] {Criterion 1}
- [ ] {Criterion 2}

**Description:**
{Description}
EOF
)"
```
**GitLab:** 同上，`--body` 换成 `--description`：
```bash
glab issue create \
  --title "Issue #{n}: {Title}" \
  --description "$(cat <<'EOF'
<Issue Template 内容>
EOF
)"
```

### 6. Document
```markdown
| # | Title | Priority | Status |
|---|-------|----------|--------|
| 10 | Login | P0 | Open |
```

## Mandatory Checks (before every create)
- **One issue = one vertical story** — 混合清单 / 多个独立事项 → 拆成多个 issue
- **Main-accurate references** — 路径 / 行号 / 测试名 / 计数 / AC 可达路径对当前 main 核对一致
- **Clean title** — 无多余引号 / 格式残留
- **Waiting tasks** — 等用户指导的任务打 label `waiting for user guidance`（或项目等价 label）

## Priority
| Priority | When |
|----------|------|
| P0 | Blocker |
| P1 | Core functionality |
| P2 | Nice to have |

## Clarifying Questions
When vague, ask: scope? users? success criteria? constraints?

## Common Issues
| Problem | Solution |
|---------|----------|
| Newlines collapsed | Use `'EOF'` not `"EOF"` |
| Vague requirements | Ask before splitting |
| Horizontal slicing | Each must ship alone |
| No dependencies | Always list blocking issues |
| Mixed checklist in one issue | Split into one issue per vertical story |
| Stale paths / line numbers / test counts | Verify against current main before create |
| Title with stray quotes / formatting | Clean the title |
| Waiting on user decision | Add `waiting for user guidance` label |
