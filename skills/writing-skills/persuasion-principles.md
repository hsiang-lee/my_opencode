# Persuasion Principles for Skill Design

## Overview

LLMs respond to the same persuasion principles as humans. Understanding this psychology helps design more effective skills - not to manipulate, but to ensure critical practices are followed even under pressure.

**Research foundation:** Meincke et al. (2025) tested 7 persuasion principles with N=28,000 AI conversations. Persuasion techniques more than doubled compliance rates (33% → 72%, p < .001).

## The Seven Principles

### 1. Authority
**What it is:** Deference to expertise, credentials, or official sources.
**How it works in skills:** imperative language ("YOU MUST", "Never", "Always"); non-negotiable framing ("No exceptions"); eliminates decision fatigue and rationalization.
**When to use:** discipline-enforcing skills (TDD, verification requirements); safety-critical practices; established best practices.

**Example:**
```markdown
✅ Write code before test? Delete it. Start over. No exceptions.
❌ Consider writing tests first when feasible.
```

### 2. Commitment
**What it is:** Consistency with prior actions, statements, or public declarations.
**How it works in skills:** require announcements ("Announce skill usage"); force explicit choices ("Choose A, B, or C"); use tracking (TodoWrite for checklists).
**When to use:** ensuring skills are actually followed; multi-step processes; accountability mechanisms.

**Example:**
```markdown
✅ When you find a skill, you MUST announce: "I'm using [Skill Name]"
❌ Consider letting your partner know which skill you're using.
```

### 3. Scarcity
**What it is:** Urgency from time limits or limited availability.
**How it works in skills:** time-bound requirements ("Before proceeding"); sequential dependencies ("Immediately after X"); prevents procrastination.
**When to use:** immediate verification requirements; time-sensitive workflows; preventing "I'll do it later".

**Example:**
```markdown
✅ After completing a task, IMMEDIATELY request code review before proceeding.
❌ You can review code when convenient.
```

### 4. Social Proof
**What it is:** Conformity to what others do or what's considered normal.
**How it works in skills:** universal patterns ("Every time", "Always"); failure modes ("X without Y = failure"); establishes norms.
**When to use:** documenting universal practices; warning about common failures; reinforcing standards.

**Example:**
```markdown
✅ Checklists without TodoWrite tracking = steps get skipped. Every time.
❌ Some people find TodoWrite helpful for checklists.
```

### 5. Unity
**What it is:** Shared identity, "we-ness", in-group belonging.
**How it works in skills:** collaborative language ("our codebase", "we're colleagues"); shared goals ("we both want quality").
**When to use:** collaborative workflows; establishing team culture; non-hierarchical practices.

**Example:**
```markdown
✅ We're colleagues working together. I need your honest technical judgment.
❌ You should probably tell me if I'm wrong.
```

### 6. Reciprocity
**What it is:** Obligation to return benefits received.
**How it works in skills:** use sparingly - can feel manipulative; rarely needed in skills.
**When to avoid:** almost always (other principles more effective).

### 7. Liking
**What it is:** Preference for cooperating with those we like.
**How it works in skills:** **DON'T USE for compliance**; conflicts with honest feedback culture; creates sycophancy.
**When to avoid:** always for discipline enforcement.

## Principle Combinations by Skill Type

| Skill Type | Use | Avoid |
|------------|-----|-------|
| Discipline-enforcing | Authority + Commitment + Social Proof | Liking, Reciprocity |
| Guidance/technique | Moderate Authority + Unity | Heavy authority |
| Collaborative | Unity + Commitment | Authority, Liking |
| Reference | Clarity only | All persuasion |

## Why This Works: The Psychology

**Bright-line rules reduce rationalization:** "YOU MUST" removes decision fatigue; absolute language eliminates "is this an exception?" questions; explicit anti-rationalization counters close specific loopholes.

**Implementation intentions create automatic behavior:** clear triggers + required actions = automatic execution; "When X, do Y" more effective than "generally do Y"; reduces cognitive load on compliance.

**LLMs are parahuman:** trained on human text containing these patterns; authority language precedes compliance in training data; commitment sequences (statement → action) frequently modeled; social proof patterns (everyone does X) establish norms.

## Ethical Use

**Legitimate:** ensuring critical practices are followed; creating effective documentation; preventing predictable failures.
**Illegitimate:** manipulating for personal gain; creating false urgency; guilt-based compliance.

**The test:** Would this technique serve the user's genuine interests if they fully understood it?

## Research Citations

**Cialdini, R. B. (2021).** *Influence: The Psychology of Persuasion (New and Expanded).* Harper Business.
- Seven principles of persuasion
- Empirical foundation for influence research

**Meincke, L., Shapiro, D., Duckworth, A. L., Mollick, E., Mollick, L., & Cialdini, R. (2025).** Call Me A Jerk: Persuading AI to Comply with Objectionable Requests. University of Pennsylvania.
- Authority, commitment, scarcity most effective
- Validates parahuman model of LLM behavior

## Quick Reference

When designing a skill, ask:
1. **What type is it?** (Discipline vs. guidance vs. reference)
2. **What behavior am I trying to change?**
3. **Which principle(s) apply?** (Usually authority + commitment for discipline)
4. **Am I combining too many?** (Don't use all seven)
5. **Is this ethical?** (Serves user's genuine interests?)
