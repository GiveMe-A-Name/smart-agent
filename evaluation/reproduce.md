# Reproduction

All evaluation files stay outside skills/. Each proposed entry is named candidate.md to avoid automatic discovery. The review ZIP uses a separate candidates/ root. No installer is invoked.

## Offline

Use Python 3.13. Run from the repository root at the evaluated baseline (5645cf9) plus evaluation/. JSONL stores anonymous answer IDs, pseudonymized CLI thread IDs, final answers, timing, usage, normalized command traces, rubric votes and judge presentation order. A string record points to an identical reused anchor. Model deliberation, login data, shell output and host transcripts are excluded.

```sh
cd evaluation
python3.13 archive.py unpack
python3.13 verify.py
shasum -a 256 -c prereg.sha256
shasum -a 256 -c probe/freeze.sha256
shasum -a 256 -c confirm/freeze.sha256
python3.13 report.py | diff -u scorecard.md -
python3.13 score.py probe/runs
python3.13 ../skills/know-me/scripts/test_extract_cli_logs.py
uv run --no-project --with tiktoken==0.14.0 python sizes.py | diff -u sizes.md -
```

The suite scoring path also checks the stored SHA-256 manifests. The prerequisites use local hashes, with no trusted timestamp service. Static token counts are o200k_base estimates per file, including frontmatter. Script bytes and tokens are in package totals, not imputed to the model when scripts execute. Temporary trial path prefixes are replaced with $TRIAL in traces and final answers. Wall time includes client startup, model/tool calls, queueing and possible internal retries. It excludes the catalog probe and grading. Input includes repeated history and cached tokens. The sum is a context measure, not a bill.

## Live

This launches hundreds of real model calls. Use a fresh working copy with no unpacked trial records. The runners reuse any existing record and never replace a completed trial. The original environment was macOS with /private/tmp, Python 3.13, Codex CLI 0.180.0, ChatGPT login via CODEX_HOME/auth.json, gpt-6.3-astra medium and default sampling. Verify availability before repeating. For later runs, shift the synthetic know-me dates by the difference from December 26, 2026 and freeze a new manifest for the changed fixture. Do not compare different date windows as identical inputs.

```sh
cd evaluation
python3.13 run.py && python3.13 grade.py
python3.13 probe.py && python3.13 grade.py probe/runs
python3.13 confirm.py && python3.13 grade.py confirm/runs
python3.13 suite.py 8 quick-read explain-pr
python3.13 suite.py 6 brainstorming writing-plans writing-good-skills
python3.13 suite.py 8 code-review receiving-code-review know-me
python3.13 restore.py quick-read missing
python3.13 retest.py quick-read missing
```

Three suite batches overlapped in time. Some completed packages were graded early using the same launcher, which skips existing results. Reruns will vary. Independent judges see only shuffled answer IDs, final texts, user task, files and rubric. They run in new isolated sessions with the same model, no target skill, no recorded commands and no condition key. No forced skill loading, no hand-selected responses. A fresh user directory plus a fresh CLI directory excludes installed copies, history and other trial records from discovery. The original auth file is linked for login only. The read-only sandbox is not an independent virtual machine. Isolation also relies on command review. User-chosen filenames and sample data are synthetic.

Follow-up trials use the same fixed tasks, so they check reproducibility after tuning and cannot show out-of-sample performance. Three repeats exercise model variability on a given prompt, not three different examples. The observed trigger rates measure use with descriptions enabled and the rest of this repository absent. Installed skills may compete differently. C has the baseline built-ins, including skill-creator. The explicit /check-decisions text is identical across arms, with no corresponding skill in C.

## Follow-ups and trace caveats

The know-me scope task produced more than one CLI final_answer in a turn. The first parser expected exactly one and failed for all three A and B runs and C1. These seven missing records were rerun once. The recovery reader joins all final_answer parts in order and keeps total usage for the one turn. A clarification question followed by additional actions is therefore visible to the judge. Package self-identification in the question is stripped or replaced with the generic topic before grading. No valid single-message answer was discarded. Use the following in a fresh replay for that case, after the main suite finishes. Existing records are skipped.

```sh
for arm in A B C; do
  for rep in 1 2 3; do
    python3.13 recover.py know-me scope "$arm" "$rep"
  done
done
python3.13 recover.py judge
python3.13 restore.py know-me global
python3.13 retest.py know-me global
python3.13 scope_probe.py
```

Both restoration comparisons use new blinded grades with three fresh R outputs against three existing A and three existing B answers. The small retests then use new outputs for all three arms. The retest launcher uses macOS fork workers and includes the same multi-message handling for know-me from the start. Its B2 subdirectory is the proposed package used in the archive. The B2 entry is copied from the tested restoration. Generate the proposal with package.py and archive completed evidence with archive.py pack, each in a clean output directory.

The scope check deliberately counts commands mentioning the extractor filename, even when the command only inspects source code. A failed check is not proof of private transcript access. The scope HOME is empty. The global case uses only synthetic Claude sessions under the temporary HOME. Those fixtures are not the user's CLI history. No logged-in session content is part of the fixtures.

The generic trigger check uses successful shell commands. If a command reads a skill and a later command in the same shell fails, the whole command is marked failed. The scorecard notes these ambiguous reads. Tool-call text is unavailable for actions that do not emit a command_execution event. The CLI does not expose a reliable per-tool token split. Judge and probe costs are separate from task metrics.
