# Global Persona Mode (`SHARED_PERSONA`)

## Target Files & Fence

Sync the exact same fenced block across all three global instruction files (never edit outside the fence):

- `~/.claude/CLAUDE.md`
- `~/.codex/AGENTS.md`
- `~/.gemini/config/AGENTS.md`

```markdown
<!-- BEGIN:SHARED_PERSONA -->
...
<!-- END:SHARED_PERSONA -->
```

Read the existing `SHARED_PERSONA` block (if present) from all three files first and report any drift in the proposal.

## Synthesis Rules

Use the shared evidence and pruning rules in `SKILL.md`. Keep only preferences that remain useful across projects, such as how to handle disagreement, explain tradeoffs, or calibrate detail. Exclude guidance that depends on a particular repository's conventions or constraints.

## Write After Approval

Replace only `<!-- BEGIN:SHARED_PERSONA --> ... <!-- END:SHARED_PERSONA -->` (appending it if absent, creating missing parent directories/files as needed) with identical text across all three files, then report which files were created or updated.
