# Exploratory instruction ablation

After seeing initial ungraded outputs with policy recaps and an extra directory listing, test two hypotheses on all three positive tasks. This follow-up is separate from the primary decision. No new arm can win the primary test.

* D removes the added sentence about checking files. Does this avoid extra reads on quota without missing retry verification or asking for expiry on export?
* E replaces B's output guidance with an explicit output constraint, restoring “only” from A and specifying the empty case. Does this improve criterion 5 and reduce output tokens without lowering success?

Three fresh replicates per variant/task using the original runner settings. Reuse the nine primary B outputs as anchors and regrade all 27 together in new shuffled anonymous batches by task. No adjacent tests here. Inspect tool traces, success and scores. Count an improvement as promising only if success and mean quality hold, and either criterion 5 gains ≥2/9 or mean total tokens fall ≥1%. This is a selected exploratory sample, not an independent confirmation.
