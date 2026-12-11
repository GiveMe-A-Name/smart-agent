# Repo Open Questions Mode (`OPEN_QUESTIONS`)

## Target Files & Fence

Resolve repo root via `git rev-parse --show-toplevel` (falling back to current working directory). Update only inside this fence (never edit outside the fence):

- Primary: `<repo-root>/AGENTS.md`
- Secondary: `<repo-root>/CLAUDE.md` — sync the same block only if `<repo-root>/CLAUDE.md` already exists and does not already delegate to `AGENTS.md` (list exact target files in the proposal).

```markdown
<!-- BEGIN:OPEN_QUESTIONS -->
...
<!-- END:OPEN_QUESTIONS -->
```

Read the existing `OPEN_QUESTIONS` block (if present) before drafting.

## Synthesis Rules

- An open question is an **unresolved, recurring inquiry or tension**—not a one-off todo, not a settled conclusion, and never a fact derivable from code or git history.
- **Hard cap:** **≤ 5 items total (no minimum floor)**. If 0 candidates clear the bar, report 0 and propose retiring stale items or skipping any write.
- **Merge same-root tensions:** combine different angles of the same underlying tension into 1 item instead of splitting into sub-questions.
- **Crisp phrasing:** 1 sentence per item; state the concrete unresolved tension or tradeoff directly—avoid vague umbrella slogans.
- **Internal evidence threshold:** every new candidate must recur across **≥ 2 distinct dates/sessions** in this repo's digest. Audit existing items and propose retiring any that appear resolved, superseded, or absent from recent work.
- When ≥ 1 item is kept, include this one-line anti-forcing guardrail inside the fence:
  `仅当当前话题与某条活问题存在真实结构关联时自然衔接，不要在无关任务里生硬硬套。`

## Write After Approval

Replace only `<!-- BEGIN:OPEN_QUESTIONS --> ... <!-- END:OPEN_QUESTIONS -->` (appending if absent; clearing the block if 0 items remain) in the approved file(s), report updated files, and remind the user they can inspect with `git diff`.
