# Code review instruction audit

The author needs to know whether a change is safe to merge, and whether its defenses or tests pay for themselves. Line numbers refer to 5645cf9. These are design hypotheses before scoring.

| Source | Classification and proposed handling |
| --- | --- |
| SKILL.md 2–8 | Keep routing, changed-code prerequisite and read-only boundary. Drop the repeated title and evidence preamble. |
| 12–17 | Keep tracing each changed decision to reachable callers and checking intent and deployment claims. Drop the taxonomy of boundaries and examples. Fold conflicting evidence and external coverage into findings and blind spots. |
| 21–24 | Keep risk order, placement evidence, real maintenance burden, cheaper alternatives and cheap defenses. Drop repeated priority prose. |
| 28–30 | Merge changed and missing test judgment with the few distinct rules from the reference. Drop its extra read. |
| 34–36 | Keep file and line, causal trigger, consequence, scope, actual check status and coverage limits. Merge duplicated output instructions. No automatic shell test can prove reachability or maintenance value. |
| 40–46 | Preserve the no-findings case, supported fix, merge vocabulary and mandatory sections for full reports. Omit repeated finding fields and the template read. |
| references/test-judgment.md 3–8 | Keep current need, counterexample, added protection and upkeep. Keep the shared-path and generated-source traps. Drop enforced order and generic setup examples. |
| Same 10–12 | Merge with the test rule. Omit repeated warnings about passing tests, fixed labels for unassessed dimensions and obvious permission to find no problems. |
| templates/review-output.md 3–14 | Preserve full-report headings. Remaining fields restate trace, boundaries, limits and design evidence. |
| Same 16–36 | Remove duplicate finding, verification and verdict placeholders. Use direct constraints from the entry. |

Propose a single entry with no support files. Executable checks target caller and value evidence, the floating-point counterexample and the user-visible release note. The judge assesses their meaning. Full-report field fidelity, generated code and deployment evidence remain outside this small sample.
