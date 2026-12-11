---
name: know-me
description: "Calibrate how AI agents collaborate with the user from the past month of local Claude Code, Codex, and Antigravity CLI conversations—updating either global dialogue tension and reasoning defaults across all three CLIs or repo-scoped open questions in AGENTS.md / CLAUDE.md. Use when the user asks the agent to know them better, review or calibrate dialogue style, refresh repo open questions, or sync AGENTS.md / CLAUDE.md from recent chats."
---

# Know Me

Calibrate how agents talk and reason with the user using recent multi-CLI conversation history—keeping instructions thin, zero-based, and human-approved.

## 1. Confirm Scope First

Choose between two isolated scopes (or both if explicitly requested):
- **Global (`global`):** cross-repo dialogue tension and thin shared reasoning baseline, synced across Claude Code, Codex, and Antigravity CLI.
- **Repository (`repo`):** rolling active open questions (活问题) scoped strictly to the current repository.

**If the user's request does not clearly specify global vs. repo, ask first before extracting logs or drafting.**

Once scope is clear, read **only** the matching reference(s):
- Global → [references/global-persona.md](references/global-persona.md)
- Repo → [references/repo-open-questions.md](references/repo-open-questions.md)

## 2. Extract Logs via the Bundled Script

Never raw-read JSONL transcripts directly. Run `<skill-dir>/scripts/extract_cli_logs.py` (`<skill-dir>` is the folder containing this `SKILL.md`):

```bash
# Global scope
python3 "<skill-dir>/scripts/extract_cli_logs.py" --days 30 --max-chars 60000

# Repo scope
python3 "<skill-dir>/scripts/extract_cli_logs.py" --days 30 --repo "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" --max-chars 60000
```

## 3. Shared Synthesis & Approval Invariants

Apply these rules to every scope:
- **Internal evidence gate:** Back every candidate internally with recurring cross-session evidence per the scope reference. Exclude facts derivable from code or git history, one-off issues, and generic platitudes. Normalize relative time references to absolute `YYYY-MM-DD` dates.
- **No minimum floor, merge aggressively:** Respect the scope's hard cap (**≤ 5 items**; 0 is valid—never pad). Merge overlapping ideas into one dense line and skip baseline habits models already follow.
- **Zero-noise proposal:** Present the **entire** current set alongside the **entire** proposed set (marking keep / rewrite / add / retire, target files, and final count) so the user can make subtraction tradeoffs at a glance. **Omit raw quotes and session citations from the proposal**; reveal supporting evidence only if asked.
- **Propose first, write only after approval:** Never modify any file before explicit user confirmation. Edit only inside the exact fence markers defined in the scope reference; never touch content outside the fence.
