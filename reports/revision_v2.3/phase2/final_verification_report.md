# Final Verification Report — v2.3 (G8 Phase 2)

Branch `revision/v2.3` (from `790d39b`), baseline manuscript v2.2 `73be415`. Legend: PASS / WARNING / FAIL / UNVERIFIED.

## A. Scientific accuracy

| Check | Result | Evidence |
|---|---|---|
| RQ1, RQ2 verbatim from frozen protocol | PASS | `protocol/00_FROZEN_PROTOCOL.md` lines 41, 45 |
| E1 = SDR of both standard generators; Strong on DiCE Random | PASS | protocol/00; `scripts/g3_analyze.py` |
| SDR conditional on CF found, NaN if Q = 0 | PASS | `src/sk_dice/stats.py` (ratio_ci) |
| E1 ranges 51.7–77.7% / 55.0–77.3% | PASS | `reports/g3/sdr_by_cell.csv`, `reports/g6/E1_J_vs_I.csv` (unchanged from v2.2) |
| SVC gain 61.7–82.9 pp | PASS | `reports/g5/E2.csv` 0.617–0.829; `reports/g6/E2_I.csv` 0.627–0.818; lower bounds 0.553 / 0.539 |
| Closer candidates 55–77% / 60–85% | PASS | `reports/g5` / `reports/g6/secondary_I.csv` (60–86% corrected) |
| Evaluations ratio ≈3.3× / 3.4× | PASS | co-success files g5/g6 |
| Cohort sensitivity 0.583–0.802 / 0.625–0.809 | PASS | `reports/g5/sens_nopreg_E2.csv`, `sens_dbp0keep_E2.csv` |
| kNN population and frozen categories | PASS | `scripts/g3_analyze.py`; all 6 cells "does_not_detect" both cycles |
| No K3 observed-range claim in main text | PASS | grep main.tex; Appendix C only, "no result reported" |
| Sub-sampling not used as causal explanation | PASS | 5.1 text: "we did not test why they were not returned" |
| No "first"/novelty overclaim | PASS | grep: only "first" in Appendix B ("first data-loading output") |
| All new numbers trace to saved outputs | PASS | numeric-token diff v2.2→v2.3: only the values above, protocol thresholds (0.20/0.50/0.65/0.70/0.80), software versions, float32 |

## B. Methodological description

| Check | Result | Evidence |
|---|---|---|
| DiCE Random sampler (D3) matches dice-ml 0.12 | PASS | `dice_ml/explainer_interfaces/dice_random.py` (wheel 0.12) |
| Repair (Algorithm 1) matches implementation, incl. training-range intersection and fallback | PASS | `src/sk_dice/generators.py:191–268` |
| Budget accounting (M32) | PASS | `src/sk_dice/ledger.py` |
| Algorithm 1 output "passes K1–K3 (not necessarily prediction-valid)" | PASS | generators.py |
| DiCE validity p ≤ 0.5 vs harness p < 0.5 | PASS (v2.3.1) | stated in 3.3; `explainer_base.py` l.744 |
| K3obs empty output cause | UNVERIFIED | not determinable without rerun (D9) |

## C. Literature

| Check | Result | Evidence |
|---|---|---|
| Asael et al. described as re-evaluating after projection | PASS | DOI 10.1145/3770855.3817712 (abstract) |
| SAFER metadata | PASS | ceur-ws.org/Vol-4318/paper6.pdf |
| Kanamori et al. metadata | PASS (preprint) | arXiv 2304.14606v2 |
| Final bibliographic pages/venue status at camera-ready | WARNING | R6, R7 |

## D. Formatting and anonymisation

| Check | Result | Evidence |
|---|---|---|
| Counted main content ≤ 11 pages | PASS | Conclusion ends p11; 14 pages total |
| Abstract ≤ 250 words | PASS | 243 |
| LaTeX warnings / overfull boxes | PASS | 0 / 0 |
| Fonts embedded | PASS | pdffonts |
| Visual inspection of all 14 pages | PASS | rendered and inspected; Fig. 2 text fits boxes; tables and Algorithm 1 readable |
| Grayscale readability (line styles) | PASS | Fig. 2 solid/dotted/dashed; Fig. 3 filled/open markers |
| Anonymous authors, no repo link, no author in PDF metadata | PASS | pdfinfo; grep |
| Alt text updated | PASS | `paper/latex/alt_text.md` |

## E. Repository integrity

| Check | Result | Evidence |
|---|---|---|
| Only manuscript files changed vs 73be415 | PASS | `git diff --stat`: main.tex, main.pdf, fig_workflow.tex, references.bib, alt_text.md (+ reports) |
| src/, scripts/, protocol/, reports/g1–g6 unchanged | PASS | empty diff |
| Not merged into main; no force-push; visibility/default branch untouched | PASS | — |
| Repository visibility suitable for double-blind | FAIL (blocking for submission only) | GitHub API: public |
| AI / interest declarations confirmed | UNVERIFIED (blocking for submission only) | needs author |

## Overall

**PASS WITH WARNINGS** for the revision. Submission blocked by R1 (public repository) and R2/R3 (declarations unconfirmed).

## Phase 3 (v2.3.1) verification

| Check | Result | Evidence |
|---|---|---|
| 1. Abstract within limit | PASS | unchanged, 243 words |
| 2. Counted main content ≤ 11 pages | PASS | Conclusion ends p11; total 14 pages; Data Availability bottom of p11, Acknowledgments p12 |
| 3. 3 figures, 4 tables, 3 equations, Algorithm 1 preserved | PASS | rendered PDF |
| 4. All pages readable | PASS | pages 5–11 re-inspected; Fig. 2 text fits its box |
| 5. No new unsupported claims | PASS | each new statement traced (matrix Phase 3 rows) |
| 6. F01–F06 addressed | PASS | matrix Phase 3 |
| 7. Experimental artifacts unchanged | PASS | `git diff 14fd751` touches only paper/latex/{main.tex, main.pdf, fig_workflow.tex, alt_text.md} and these reports |
| LaTeX warnings / overfull | PASS | 0 / 0 |
| AI disclosure confirmed | UNVERIFIED | provisional wording (F06) |

Overall v2.3.1: **PASS WITH WARNINGS**; submission blockers unchanged (repository public; AI disclosure and competing interests unconfirmed).
