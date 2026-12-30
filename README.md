# smart-agent

`smart-agent` is an open repository of reusable agent skills and engineering judgment frameworks.

The project is organized around one primary concept:

- `skills/`: modular skill packages that define when an agent should invoke a capability, what it is responsible for, and how success is judged

Rather than being a conventional application repository, this project serves as a structured knowledge and prompt asset library for agent-driven software engineering workflows.

## Repository Structure

```text
.
├── skills/          # Reusable skill packages
└── README.md        # Repository overview and maintainer entry point
```

Most maintained content lives under `skills/`. Each skill directory is intentionally small at the top level so that an agent can first read `SKILL.md`, then pull in only the examples, references, or templates required for the task.

## What Is a Skill?

A skill is a self-contained capability package, typically defined by `skills/<name>/SKILL.md`.
Each skill describes:

- when it should be triggered
- what problem space it owns
- what is outside its scope
- what constraints, invariants, and completion criteria apply

Some skills also include supporting materials such as:

- `examples/`: examples, edge cases, or contrast cases
- `references/`: supporting guidance and judgment frameworks
- `templates/`: reusable prompt or document templates

## Included Topics

The repository includes skills for engineering workflows and specialized analysis:

- `brainstorming`: collaboratively exploring open ideas and problems to make the possibility space clearer
- `explain-pr`: briefly explaining a PR's problem, approach, and resulting changes in conversation, grounded in the actual diff
- `quick-read`: distilling a report or document into plain, concrete answers (1–2 sentences each) covering what problem it solves and how it solves it
- `receiving-code-review`: evaluating reviewer feedback before accepting or pushing back
- `writing-good-skills`: designing compact, reusable skill instructions
- `writing-plans`: turning settled goals into scoped, verifiable execution plans
- `know-me`: turning recurring collaboration friction and user corrections from recent CLI conversations into global preferences or repository-specific guidance in `AGENTS.md` / `CLAUDE.md`
- `check-decisions`: checking the current discussion or proposal for remaining uncertainties or unstated assumptions that require a human decision (invoked explicitly with `/check-decisions`)
- [`ski-technique-analysis`](skills/ski-technique-analysis/SKILL.md) reviews alpine skiing videos across consecutive turns and generates an offline, frame-by-frame coaching report.

## Installation

This repository can be installed directly from GitHub with [`npx skills`](https://www.npmjs.com/package/skills).

Install the repository globally:

```bash
npx skills add GiveMe-A-Name/smart-agent -g
```

Preview the skills available in the repository:

```bash
npx skills add GiveMe-A-Name/smart-agent --list
```

Install a specific skill only:

```bash
npx skills add GiveMe-A-Name/smart-agent --skill explain-pr -g
```

Notes:

- `GiveMe-A-Name/smart-agent` is the GitHub shorthand source format supported by `npx skills`
- `-g` installs to the user-level skill directory instead of the current project
- `--list` shows discoverable skills without installing them
- `--skill <name>` installs only the named skill instead of the whole repository
