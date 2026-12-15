# Alternative text for figures, tables and the algorithm (v2.2)

Springer/EAI accessibility requirement: paste each entry into the alt-text field of the submission system.

**Fig. 1 (semantic-shortcut diagnostic).** Three boxes connected left to right by arrows labelled "search" and "reset". Left, "Query x": vigorous recreation No, minutes N/A, model score 0.71, high blood pressure. Middle, "DiCE CF x′" (blue border): vigorous recreation No, minutes 120 (highlighted in vermilion with a triangle marker, because a skipped question now has a value), score 0.42, not high. Right, "Reset m(x′)": vigorous recreation No, minutes N/A again, score 0.66, high blood pressure. A note says the CF breaks rule K1 and the model returns to the original class after the reset, so the CF is a semantic shortcut. The values are illustrative and do not come from a real participant.

**Fig. 2 (matched generation workflow).** Flow diagram. On the left, a "Shared sampler" box (DiCE Random draws, same seed and ranges per query) feeds three lanes. Top lane, "Random matched" (solid line): no rule check, goes straight to model evaluation. Middle lane, "SK-DiCE" (dotted line): repair with Algorithm 1, then model evaluation. Bottom lane, "Filtering" (dashed line): check rules K1–K3; valid candidates go to model evaluation, invalid candidates go down to a box "rejected: never scored, not counted". On the right, a "Model evaluation" box: each scored candidate counts toward the budget of 1600 evaluations; stop after four prediction-valid candidates.

**Fig. 3 (cross-cycle forest plot of E1).** Forest plot with one row per classifier–encoding cell (RF and XGB, each with zero, median and NaN encoding). The horizontal axis is the shortcut dependence rate of DiCE Random from 0 to 1. Each row has two intervals: 2017–2018 (filled circle, solid line) and 2015–2016 (open square, dashed line). A vertical gray dashed line marks the threshold 0.10. All twelve estimates lie between about 0.52 and 0.78, and every simultaneous 99.17% interval lies well to the right of the threshold (lowest lower bound about 0.46).

**Algorithm 1 (rule-based candidate repair).** Text box, not an image. Six numbered steps describe how SK-DiCE repairs a sampled candidate: reuse a stored result for an identical candidate; process follow-up features parents before children; set inactive features to N/A (K1); replace N/A or disallowed values by a random allowed value (K2, K3); otherwise keep the value; store and return the repaired candidate.

**Table 1.** Dependency groups (five activity groups and one smoking group), their root parent questions and the allowed values of each follow-up answer.

**Table 2.** Experimental configuration: data, label, encodings, models, queries, generators, budget and plausibility check.

**Table 3.** Primary endpoints with simultaneous 99.17% intervals: E1 (SDR of DiCE Random) and E2 (paired SVC difference, SK-DiCE minus Random matched) for each of six cells on both survey cycles, with the frozen decisions.

**Table 4.** Absolute coverage and semantic-valid coverage at 1600 evaluations for five generators on both cycles, as ranges over the six cells.
