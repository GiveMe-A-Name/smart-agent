---
name: code-review
description: "Review or judge the merge readiness of a PR, diff or local code changes."
---

Require changed code. Trace each changed behavior through its deciding branch and actual consumers. Check intent and deployment assumptions against repository evidence. Don't edit unless asked.

Lead with the highest merge risk. For each finding cite file and line, reachable trigger, impact and supported fix. Challenge misplaced or needless complexity by showing the unsupported premise, maintenance cost and simpler option. Preserve cheap useful defenses. Skip unrelated old defects and taste.

For changed or requested tests, identify the current contract, failure the assertion catches and protection beyond existing checks relative to upkeep. Shared paths can protect different callers. Source assertions cannot prove runtime behavior.

State if no findings. Report test judgment, checks passed, failed or unrun, and material blind spots. For merge decisions give Ready to merge, Ready with fixes or Not ready. For full reports include Change Model and Design Assessment.
