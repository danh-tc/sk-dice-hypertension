# Master review log: SK-DiCE manuscript v2.3 (Phase 1)

- **Baseline:** v2.2, commit `73be4155041ca898381320c5e8e0853615cf6938`.
- **Input:** the "Master Revision Brief — SK-DiCE Manuscript v2.3" (2026-12-16). The 290 individual review notes (R01–R290) were **not** available to this audit, so requirements are grouped from the brief's consolidated sections and cannot be mapped to R-numbers. If the notes are shared, each group below can be tagged with its R-IDs.
- **Status codes:** APPROVED REQUIREMENT (author stated it; no check needed) · VERIFICATION REQUIRED (depends on a fact that must be checked) · AUTHOR DECISION REQUIRED · READY FOR REVISION (checked in `verification_report.md`; edit drafted in `revision_matrix.md`) · BLOCKED (cannot proceed until a decision or an external action).
- A requirement is marked READY only if this audit checked it against code, outputs or protocol. Appearing in the brief is not treated as verification.

## A. Positioning and narrative

| ID | Requirement (brief §) | Evidence / check | Matrix rows | Status |
|---|---|---|---|---|
| A1 | New title "When Counterfactuals Rely on Structural Missingness: Semantic Shortcuts in Health Survey Data" (5.1) | author-approved; protocol title differs (record, not a deviation of endpoints) | M01 | APPROVED REQUIREMENT |
| A2 | Empirical diagnostic study; SK-DiCE as verification/mitigation, not an algorithm (4.3) | protocol 00 §1; current text already avoids novelty claims | M07, M09 | READY FOR REVISION |
| A3 | Six contribution elements incl. kNN and filtering-vs-repair trade-off (4.3) | all six supported by outputs (verification §1) | M07 | READY FOR REVISION |
| A4 | Preserve frozen RQs; document any rewording (4.4) | RQ1 rewording keeps meaning; RQ2 says "remove" instead of frozen "mitigate" (V-P2) | M06 | READY FOR REVISION |
| A5 | Do not claim "first" without literature support (4.2, 6D) | targeted audit found no direct overlap but is not systematic | M09 | READY FOR REVISION |

## B. Abstract and Introduction

| ID | Requirement | Evidence / check | Matrix | Status |
|---|---|---|---|---|
| B1 | Abstract order problem → gap → method → evidence → mitigation → implication; define SDR, SVC; reset of all K1-violating children; name NHANES, RF, XGBoost, DiCE; 51.7–77.7%; SK-DiCE 100% coverage/SVC; ≤ 250 words (5.2) | numbers E-1, E-2, E-20–E-22; draft ≈ 240 words | M02 | VERIFICATION REQUIRED (final word count after edits) |
| B2 | Abstract kNN sentence population | V-K1: primary CFs, not "returned" | M02 | READY FOR REVISION |
| B3 | Introduction narrative order; DiCE and Fig. 1 placement; abbreviations at first use (5.3) | structural, no evidence needed | M03–M05, M36 | READY FOR REVISION |
| B4 | No clinical-advice, causal or "all inconsistent CFs are shortcuts" implications; model has a role (5.3) | Eq. 1 and protocol 00 §3.4 | M03, M04, M05, M36 | READY FOR REVISION |
| B5 | Distinguish training-time preprocessing from generation/prediction-time consistency (5.3) | conceptual; ties to D6 below | (in M33) | READY FOR REVISION |

## C. Related Work

| ID | Requirement | Evidence / check | Matrix | Status |
|---|---|---|---|---|
| C1 | Four categories; one closing synthesis; remove per-category gap statements (5.4) | — | M08–M11 | READY FOR REVISION |
| C2 | Accurate comparison with GeCo, Asael, Leofante, Thieu, Mitra (5.4) | Asael re-checks the label after projection (full text); not a rate | M08 | VERIFICATION REQUIRED (author to confirm wording against the KDD version) |
| C3 | Consider adjacent work found in audit: Kanamori et al. (recourse with missing values), SAFER (XAI-KG@ISWC 2026) | verification §4 | — | AUTHOR DECISION REQUIRED (D7) |

## D. Methodology

| ID | Requirement | Evidence / check | Matrix | Status |
|---|---|---|---|---|
| D1 | Feature roles; smoking status derived; K1 applicability, K2 completeness, K3 allowed values (5.5) | `data.py:160–162`; cohort excludes refused/unknown SMD650 (G1 report line 66) | M12, M13 | READY FOR REVISION (K2 sentence: VERIFICATION REQUIRED for PAQ refused/unknown handling) |
| D2 | Reset scoping: fixed model, joint reset, other features fixed, model encoding, no real-world causality (5.5) | protocol 00 §3.3–3.4; `p1_check.csv` | M14 | READY FOR REVISION |
| D3 | SDR conditional on coverage; undefined when Q = 0 (5.5) | `stats.py:28` returns NaN | M21 | READY FOR REVISION |
| D4 | Reset validation as purpose → procedure → result; move fill/range checks to appendix (5.5, 7) | E-15 | M15 | READY FOR REVISION |
| D5 | Matched strategy: shared sampler/seed/ranges; post-hoc off; different number of processed candidates; filter rejects unscored; repair before evaluation; evaluations ≠ total cost; stopping behaviour (5.5) | V-I1 (sampler description wrong), V-I4, V-I5, V-I9, V-I18 | M16, M17 | AUTHOR DECISION REQUIRED (D3: wording of DiCE's random sub-sampling) |
| D6 | Algorithm 1: explicit loop; output not necessarily prediction-valid; all listed details kept; no logic change (5.5) | V-I6, V-I7 | M18 | READY FOR REVISION |

## E. Experimental setup

| ID | Requirement | Evidence / check | Matrix | Status |
|---|---|---|---|---|
| E1 | Frozen protocol vs preregistration; exploration on J; new outputs/models/queries; I unused; deviations before affected results (5.6) | V-P1, V-P3, V-P4 | M19 | READY FOR REVISION |
| E2 | GeCo removal reason | DEVIATIONS #3: author decision, before any CF result | M19 | READY FOR REVISION |
| E3 | Move loader fix, stall guard, state identity to appendix (5.6) | DEVIATIONS #1–#2 | M19 | READY FOR REVISION |
| E4 | Cohort and exclusion, label, DBP = 0 handling, no medication/weights, encodings, one-hot smoking, hyperparameters, versions, five seeds, query selection, queries vs people, cycles separate (5.6) | E-40–E-44; DBP = 0 rule and exclusion order missing from Table 2; software versions (dice-ml 0.12, Python 3.12) partly missing | — | VERIFICATION REQUIRED (exact versions from `reports/g1/pip_freeze.txt`; add to Table 2 or appendix) |
| E5 | "High blood pressure prediction/screening", not hypertension diagnosis (5.6) | label is measured BP | M02, M34 | READY FOR REVISION (apply consistently, incl. title of Table 2 and Conclusion) |
| E6 | Distance in canonical space, independent of encoding; feature-wise proximity limitation (5.6) | V-I10 | M20; limitation in F4 | READY FOR REVISION |
| E7 | Budget: counting, sentinel scores, no calls past cap, KD-tree setup, batch-level stopping (5.6) | V-I1, V-I5, E-43 | M16, M17 | READY FOR REVISION |
| E8 | Thresholds 0.10/0.05 are study-specific; decision-rule order and denominators (5.6) | protocol 00 §8.3, §10.1; `g3_analyze.py`, `g5_analyze.py::band` | M21 | READY FOR REVISION |

## F. Results, robustness, discussion, limitations, conclusion

| ID | Requirement | Evidence / check | Matrix | Status |
|---|---|---|---|---|
| F1 | RQ1 numbers, Strong/Replicated, three encodings, NaN − zero (5.7) | E-1–E-6 | M22, M23 | READY FOR REVISION |
| F2 | Genetic SDR with coverage; no causal attribution (5.7) | E-7 | — (text already association-only; add coverage pointer to Table 4) | READY FOR REVISION |
| F3 | Candidate-level 85–91%; closer alternatives 55–77% / 60–86%; median values; heading change (5.7) | E-8–E-12; **60–86% is wrong, should be 60–85%** | M24, M25 | READY FOR REVISION |
| F4 | kNN: AUROC vs threshold rate; population; limited to tested configurations (5.7) | **brief says "all returned CFs"; code uses primary CFs of DiCE Random + Genetic** (V-K1) | M26 | READY FOR REVISION (follows code, not brief) |
| F5 | RQ2: 61.7–82.9 pp; better 6/6; 100% coverage/SVC by construction; no coverage loss (5.8) | E-20–E-22 | M27 | READY FOR REVISION |
| F6 | Filtering vs SK-DiCE: +0.057/+0.035; per-cell bands; not replicated; +146; 3.3–3.5×; proximity (5.8) | E-23–E-27; ratio is 3.3 (J) and 3.4 (I) | M28, M38 | READY FOR REVISION |
| F7 | Robustness summaries; post-hoc aggregate only; frozen kNN labels; ablation; budget; sensitivity limited to J (5.9) | E-29–E-37; **K3 observed-range evidence file empty** (V-S7) | M29–M32, M37 | AUTHOR DECISION REQUIRED (D4, D5) |
| F8 | Discussion reframed; remove "cheap"; dependency-aware preprocessing as unbenchmarked alternative (5.10) | no new empirical claim | M33 | READY FOR REVISION |
| F9 | Limitations in four groups with the 13 listed items (5.11) | all items supported (protocol 00 §1, §4.3, §6, §7.3; DEVIATIONS #3) | — (to be drafted in Phase 2; current four bullets cover 11 of 13: add feature-wise proximity and evaluations ≠ total cost) | READY FOR REVISION |
| F10 | Conclusion answers both RQs; no "only through", "filtering was enough" (5.12) | E-1, E-13, E-20–E-27 | M34 | READY FOR REVISION |

## G. Declarations, references, formatting

| ID | Requirement | Evidence / check | Matrix | Status |
|---|---|---|---|---|
| G1 | Accurate Data Availability; no false claim about code access (5.13) | **repository is public** (V-D1) | M35 | BLOCKED (D1) |
| G2 | AI-use disclosure covers Claude, ChatGPT and any other tools (5.13) | current text names Claude only (author-chosen verbatim); earlier version named ChatGPT | — | AUTHOR DECISION REQUIRED (D2) |
| G3 | Competing interests verified with authors (5.13) | "no competing interests" in v2.2 | — | AUTHOR DECISION REQUIRED (D2) |
| G4 | Bibliography audit (5.13) | 12 entries PASS (verification §5) | — | READY FOR REVISION |
| G5 | Formatting: limits, captions, alt text, algorithm, declarations, appendix placement (6E) | verification §6 | — | READY FOR REVISION |
| G6 | Appendix transfers (7) | page_budget.md §4 | M15, M19, M37 | AUTHOR DECISION REQUIRED (D5: appendix at all, since RAIDS excludes it from the page count but reviewers may skip it) |

## H. Items in the brief that conflict with the evidence

| Brief text | Evidence | Proposed handling |
|---|---|---|
| 5.7 kNN: "The analysis concerns all returned CFs, not only primary CFs." | `scripts/g3_analyze.py:116–125, 339`: kNN scores are computed for primary CFs (`P`) of `dice_random` and `dice_genetic`; protocol 00 §7.3 specifies primary CFs | Follow the code and protocol (M26) |
| 5.7: "60–86% on 2015–2016" | `reports/g6/g3_I/mechanism_shortcut_cost.csv`: 0.601–0.855 | Report 60–85% (M25) |
| 5.8: "Approximately 3.3–3.5 times as many" | 3.32 (J), 3.44 (I) pooled | Report 3.3 and 3.4 (M28) |
| 5.9: "Using observed rather than codebook K3 ranges" as an E2 sensitivity to preserve | `reports/g5/sens_k3obs_E2.csv` is empty; G5 report says no discriminating power | Author decision D4 |
