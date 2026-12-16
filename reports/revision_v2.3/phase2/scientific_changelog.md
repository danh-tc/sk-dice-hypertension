# Scientific Changelog — v2.2 → v2.3

Scope: manuscript text only. **No experiment, rerun, statistical re-analysis, source-code, protocol, data-processing, model, query, metric or decision-rule change** (D9). `git diff 73be415..revision/v2.3` touches only `paper/latex/{main.tex, main.pdf, fig_workflow.tex, references.bib, alt_text.md}` and adds `reports/revision_v2.3/`.

## Changes to scientific claims

1. **RQ1/RQ2 (M21, D6.1).** Both RQs now quote `protocol/00_FROZEN_PROTOCOL.md` §2 verbatim ("…mitigate semantic shortcuts under comparable search budgets?").
2. **Shortcut definition (D6.2).** Dependence is stated as relative to one intervention (the applicability reset with model and other features fixed); "not every inconsistent CF is a shortcut".
3. **SDR (M09/M21).** Conditional on a CF being found; undefined if Q = 0; always read with coverage (`stats.ratio_ci`).
4. **Sampler description (D3).** DiCE Random in dice-ml 0.12: 100 rows with one random value per mutable feature; each sweep sets one more random feature per row (changes accumulate) and scores all rows; stops after ≥2 sweeps once ≥4 distinct valid rows exist; if more, 4 are chosen at random; returned rows are re-scored. The primary CF is selected from returned CFs, not all evaluated candidates. Random matched / Filtering / SK-DiCE share this sampler, seed and ranges. Sub-sampling is stated as an implementation fact; it is **not** claimed to explain the closer-candidate result.
5. **Closer candidates (D6.4).** 55–77% (2017–2018) and **60–85%** (2015–2016; was 60–86%).
6. **kNN check (D6.3).** Applied to primary CFs of DiCE Random and DiCE Genetic pooled per cell; AUROC 0.63–0.94 / 0.60–0.95; at the frozen threshold flags 0–19% / 0–12%; every cell "does not detect"; frozen categories in Appendix C.
7. **Filtering vs repair (D6.5, D6.6).** SVC difference between SK-DiCE and Filtering equals their coverage difference; SK-DiCE used **about 3.3×** (2017–2018) and **3.4×** (2015–2016) as many evaluations on co-solved queries (was 3.3–3.5×).
8. **E1 (D6.7).** Frozen E1 = SDR of both standard generators; the Strong decision is based on DiCE Random. DiCE Genetic results reported as an association (lower coverage 0.75–0.91), cause not determined.
9. **New: SVC gain range.** SK-DiCE raises SVC over Random matched by 61.7–82.9 pp (from `reports/g5/E2.csv` 0.617–0.829 and `reports/g6/E2_I.csv` 0.627–0.818); described as by construction.
10. **K3 observed ranges (D4).** Claim removed from main text. Appendix C: saved output `reports/g5/sens_k3obs_E2.csv` is empty, no result reported; the check is not called uninformative by construction, because the repair's training-range lower end is the N/A code 0 and it can fall back to all allowed values; whether evaluated values left observed ranges was not recorded.
11. **Budget accounting (M32).** Query score and final re-score count; rows past the cap get a non-valid score without a model call; KD-tree setup of DiCE Genetic (3,558 / 3,781 training rows) is separate; evaluations ≠ total cost.
12. **Dependency-aware preprocessing (D6.8)** presented as an unbenchmarked alternative.
13. **Related work (D7).** Asael et al.: re-evaluate CFs after projection and keep a projected CF only if the desired class holds; share lost not reported. Added SAFER (Ashrah et al., XAI-KG@ISWC 2026, CEUR Vol. 4318) and Kanamori et al. (recourse with missing values, arXiv 2304.14606v2).
14. **Novelty (D8).** "We define / measure / test / compare"; no "first" claim; title made descriptive.
15. **Moved to appendix (D5).** K2/K3 secondary diagnostics (A), protocol deviations and software versions (B), kNN categories, sensitivity, post-hoc sparsity, cohort ranges 0.583–0.802 / 0.625–0.809 (C). Numbers unchanged from v2.2 or taken directly from saved CSVs.
16. **Declarations (D1, D2).** Data and Code Availability provisional (location withheld for anonymity, no new release commitment). Acknowledgments name Claude and ChatGPT with roles (pending author confirmation).
17. **Figure 2 / Algorithm 1 (M25/M26).** Fig. 2 text matches the sampler (sweeps, ≥2 sweeps, four valid rows, cap of 1600). Algorithm 1 has explicit input/output; output passes K1–K3 but is not necessarily prediction-valid. Alt text updated.

## v2.3.1 — Final Consistency Patch (Phase 3)

No numerical result, RQ, endpoint or threshold changed. No experiment or rerun.

- F01 Introduction: "However, a constraint violation alone does not establish that prediction validity depends on it."
- F02 Sampler: full stopping conditions (≥2 sweeps and ≥4 distinct valid rows, or sweeps exhausted after one per mutable feature, 19); feature per sweep drawn with replacement; DiCE internal validity p ≤ 0.5 vs study criterion p < 0.5. Fig. 2 and alt text updated.
- F03 Robustness scope: "Unless otherwise stated, robustness analyses were conducted on the 2017–2018 cycle"; both-cycle diagnostics (K2/K3, post-hoc sparsity) now marked; limitation narrowed to ablation, budget and cohort analyses.
- F04 Conclusion: kNN result stated on primary CFs of DiCE Random and DiCE Genetic pooled per cell.
- F05 Budget: scoped to tested budgets 100/400/1600; equivalence at 100 kept (+0.017 [0.001, 0.034]).
- F06 Acknowledgments: separate Claude / ChatGPT roles (author's provisional wording, not confirmed by all authors).
- Page-budget trims (wording only).
