# Repository Guidance (`REPO_GUIDANCE`)

## Target Files

Resolve the repository root with `git rev-parse --show-toplevel`, falling back to the current directory. Use `AGENTS.md` at the root. Sync the same block to `CLAUDE.md` only if it already exists at the root and does not delegate to `AGENTS.md`.

```markdown
<!-- BEGIN:REPO_GUIDANCE -->
...
<!-- END:REPO_GUIDANCE -->
```

Read the existing blocks in all target files before drafting. If a legacy `OPEN_QUESTIONS` block exists, show it in the current set and explicitly propose its retirement. Its contents alone provide no evidence for new rules.

## Synthesis Rules

Apply the shared evidence and pruning rules in `SKILL.md` using only this repository's digest. Look for recurring friction or corrections that reveal how the user wants to collaborate here, how they weigh project tradeoffs, or which project-specific pitfalls cause rework.

For each rule, identify the project context that changes what the agent should do. Exclude broadly applicable preferences, unresolved questions, and one-off tasks. A topic coming up repeatedly does not establish collaboration friction.

## Write After Approval

Replace the approved `REPO_GUIDANCE` block or append it if absent. Remove a legacy `<!-- BEGIN:OPEN_QUESTIONS --> ... <!-- END:OPEN_QUESTIONS -->` block only if its retirement was approved. If no rules remain, remove only approved obsolete blocks and skip creating empty blocks or files. Report updated files and how to inspect them with `git diff`.
