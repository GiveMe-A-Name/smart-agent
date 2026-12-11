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

- Cover only two thin cross-repo angles:
  - **Dialogue tension:** how to push back, avoid fluff or sycophancy, admit flaws, and test contradictions.
  - **Shared reasoning baseline:** skip beginner recaps; surface boundaries, counterexamples, and ROI by default.
- **Hard cap:** **≤ 5 rules total** inside the fence (no minimum floor, no forced subheadings).
- **Merge and prune:** combine overlapping rules into one crisp principle; omit default habits models already follow (e.g., answering every question asked).
- **Internal evidence threshold:** every candidate must be backed internally by **≥ 2–3 distinct sessions** where default agent behavior caused friction, pushback, or wasted basics.
- Keep repo-specific facts, domain catalogs, facts derivable from code/git, and open questions out of global scope.

## Write After Approval

Replace only `<!-- BEGIN:SHARED_PERSONA --> ... <!-- END:SHARED_PERSONA -->` (appending it if absent, creating missing parent directories/files as needed) with identical text across all three files, then report which files were created or updated.
