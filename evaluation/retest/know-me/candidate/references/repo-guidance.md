Use the extractor's repo root. Read `AGENTS.md` plus existing root `CLAUDE.md` unless it delegates to AGENTS.md. Compare `<!-- BEGIN:REPO_GUIDANCE -->` … `<!-- END:REPO_GUIDANCE -->` blocks. Include legacy `OPEN_QUESTIONS` blocks in the current set and propose retirement. They supply no evidence.

Require a project-specific reason to act differently. Repeated topics alone, open questions and one-off tasks don't qualify.

After approval sync the block (append if missing). Delete only approved obsolete blocks, including legacy ones. With zero rules create no block or file. Report changes and how to inspect via `git diff`.
