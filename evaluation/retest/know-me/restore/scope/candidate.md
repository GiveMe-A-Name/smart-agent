---
name: know-me
description: "Derive global or project guidance (AGENTS.md / CLAUDE.md) from recurring corrections in recent local CLI chats. Use to learn the user's collaboration preferences or project pitfalls."
---

**If the user’s request does not clearly specify global vs. repo, ask first before extracting logs or drafting.** Both only by request. Per scope, read its reference and run `python3 <skill-dir>/scripts/extract_cli_logs.py` with the indicated options. Never read raw logs.

- Global · [references/global-persona.md](references/global-persona.md), no options
- Repo · [references/repo-guidance.md](references/repo-guidance.md), add `--repo "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"`

Require the same avoidable friction in ≥2 distinct sessions per scope. Count one incident once. Keep 0–5 distinct actions that would have prevented it. Exclude generic, readily discoverable or already enforced advice.

Propose retiring stale or unsupported rules. Compare complete current and proposed sets side by side (keep/rewrite/add/retire, targets, final counts). One principle per line, dates YYYY-MM-DD. Omit incident details, quotes and session IDs unless evidence requested. Wait for explicit approval. Edit only approved blocks.
