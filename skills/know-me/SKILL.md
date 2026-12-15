---
name: know-me
description: "Learn global or repository-specific collaboration guidance from the past month of local Claude Code, Codex, and Antigravity CLI conversations. Use when the user asks the agent to know them better, calibrate dialogue or reasoning, learn from repeated corrections or project pitfalls, or update AGENTS.md / CLAUDE.md from recent chats."
---

# Know Me

What could a future agent have known upfront to avoid the same collaboration friction or user corrections?

## 1. Confirm Scope First

Choose one scope unless the user explicitly requests both.
- **Global (`global`)** covers collaboration and reasoning preferences that apply across repositories.
- **Repository (`repo`)** covers collaboration preferences, judgment calls, and recurring pitfalls specific to the current repository.

**If the user's request does not clearly specify global vs. repo, ask first before extracting logs or drafting.**

Once scope is clear, read **only** the matching references.
- Global → [references/global-persona.md](references/global-persona.md)
- Repo → [references/repo-guidance.md](references/repo-guidance.md)

## 2. Extract Logs via the Bundled Script

Never raw-read JSONL transcripts directly. Run `<skill-dir>/scripts/extract_cli_logs.py` (`<skill-dir>` is the folder containing this `SKILL.md`):

```bash
# Global scope
python3 "<skill-dir>/scripts/extract_cli_logs.py" --days 30 --max-chars 60000

# Repo scope
python3 "<skill-dir>/scripts/extract_cli_logs.py" --days 30 --repo "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" --max-chars 60000
```

## 3. Derive Guidance for Each Scope

- **Require recurrence.** For each rule, identify the same collaboration friction or user correction in **at least two distinct sessions** within scope. Repeated mentions of one incident count once. Never generalize from a single incident, regardless of severity or predicted recurrence.
- **Check preventive value.** Identify what the agent would have done differently in those sessions. Skip guidance already enforced by other instructions, code, or automation. Omit generic advice and facts readily available from code or git.
- **Reassess the whole set.** Merge overlapping rules and propose retiring stale or unsupported ones. Write one actionable principle per line, omitting incident narratives. Normalize relative dates to `YYYY-MM-DD`. Keep **0–5 rules per scope**.

## 4. Propose Before Writing

Show the complete current and proposed sets side by side, marking keep / rewrite / add / retire, target files, and final counts. Keep quotes and session references private unless the user asks for evidence.

Wait for explicit approval before editing. Change only the approved blocks defined in the matching reference. Preserve all surrounding content.
