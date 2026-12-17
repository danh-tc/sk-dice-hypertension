# Alternative text for figures, tables and the algorithm (v2.3)

Springer/EAI accessibility requirement: paste each entry into the alt-text field of the submission system.

**Fig. 1 (semantic-shortcut diagnostic).** Three boxes connected left to right by arrows labelled "search" and "reset". Left, "Query x": vigorous recreation No, minutes N/A, model score 0.71, high blood pressure. Middle, "DiCE CF x′" (blue border): vigorous recreation No, minutes 120 (highlighted in vermilion with a triangle marker, because a skipped question now has a value), score 0.42, not high. Right, "Reset m(x′)": vigorous recreation No, minutes N/A again, score 0.66, high blood pressure. A note explains that the CF achieves the desired prediction but violates a survey rule. After resetting the inapplicable answer to N/A, the CF loses its desired prediction, revealing a semantic shortcut. The values are illustrative and do not come from a real participant.

**Fig. 2 (matched generation workflow).** Flow diagram. On the left, a "Shared sampler" box (DiCE Random sweeps, same seed and ranges per query) feeds three lanes. Top lane, "Random matched" (solid line): no rule check, goes straight to model evaluation. Middle lane, "SK-DiCE" (dotted line): repair with Algorithm 1, then model evaluation. Bottom lane, "Filtering" (dashed line): check rules K1–K3; valid candidates go to model evaluation, invalid candidates go down to a box "rejected: never scored, not counted". On the right, a "Model evaluation" box: each scored row counts toward the cap of 1600 evaluations; stop after at least two sweeps once four valid rows are held, or when the sweeps run out (DiCE counts p ≤ 0.5 as valid; the study requires p < 0.5).

**Fig. 3 (cross-cycle forest plot of E1).** Forest plot with one row per classifier–encoding cell (RF and XGB, each with zero, median and NaN encoding). The horizontal axis is the shortcut dependence rate of DiCE Random from 0 to 1. Each row has two intervals: 2017–2018 (filled circle, solid line) and 2015–2016 (open square, dashed line). A vertical gray dashed line marks the threshold 0.10. All twelve estimates lie between about 0.52 and 0.78, and every simultaneous 99.17% interval lies well to the right of the threshold (lowest lower bound about 0.46).

**Algorithm 1 (rule-based candidate repair).** Text box, not an image. Input: a raw candidate from the shared sampler, rules K1–K3, the training range of each feature and a per-query store. Output: a candidate that passes K1–K3, not necessarily prediction-valid. Three numbered steps: (1) if the candidate is in the store, return the stored repair; (2) copy the candidate and, for each follow-up feature in dependency order (days, then minutes of each activity group; smoking status; cigarettes per day), read its activity from its parent, set it to N/A if inactive (K1), otherwise replace an N/A or disallowed value by a random allowed value within its training range, falling back to all allowed values (K2, K3), else keep the value; (3) store and return the repaired candidate. A note says root parents, immutable and ungrouped features are never changed.

**Table 1.** Dependency groups (five activity groups and one smoking group), their root parent questions and the allowed values of each follow-up answer.

**Table 2.** Experimental configuration: data, label, encodings, models, queries, generators, budget and plausibility check.

**Table 3.** Primary endpoints with simultaneous 99.17% intervals: E1 (SDR of DiCE Random) and E2 (paired SVC difference, SK-DiCE minus Random matched) for each of six cells on both survey cycles, with the frozen decisions.

**Table 4.** Absolute coverage and semantic-valid coverage at 1600 evaluations for five generators on both cycles, as ranges over the six cells.
