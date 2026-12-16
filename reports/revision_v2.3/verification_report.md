# Verification report: SK-DiCE manuscript v2.2 (Phase 1, v2.3 revision)

- **Baseline:** `paper/latex/main.tex` and `main.pdf` at commit `73be4155041ca898381320c5e8e0853615cf6938` (branch `main`).
- **Audit date:** 2026-12-16.
- **Scope:** read-only audit. No manuscript, code, protocol or result file was changed. No experiment was run.
- **Status codes:** PASS, WARNING (true but imprecise, incomplete, or at risk of misreading), FAIL (manuscript text conflicts with the evidence or the code), UNVERIFIED (no evidence file, or no access to it).
- **Abbreviations:** J = NHANES 2017–2018; I = NHANES 2015–2016; "cell" = classifier × encoding (6 per cycle).

## 0. Summary of findings

| Severity | ID | Finding |
|---|---|---|
| FAIL | V-K1 | kNN analysis is described as "among all returned CFs" (Results §5.1, abstract "returned shortcut CFs"). The code and the protocol use the **primary CFs of DiCE Random and DiCE Genetic, pooled** per cell. The master brief repeats the wrong population ("all returned CFs, not only primary CFs"). |
| FAIL | V-M3 | "60–86%" (I, strictly closer valid alternative). The source gives 0.601–0.855, which rounds to **60–85%**. |
| FAIL | V-I1 | Description of the DiCE Random sampler ("draws candidates uniformly … in batches of 100 and stops once it has found four prediction-valid candidates") does not match dice-ml 0.12 (see §2.1). |
| FAIL | V-S7 | The K3 observed-range sensitivity ("E2 stayed better … used observed instead of codebook ranges for K3") has an **empty** evidence file (`reports/g5/sens_k3obs_E2.csv`, 0 rows). The G5 report says the result is identical to the main run because DiCE never samples outside the training range, so the check has no discriminating power. |
| FAIL | V-P2 | RQ2 wording in the paper ("remove semantic shortcuts") differs from the frozen RQ2 ("mitigate semantic shortcuts"). |
| WARNING | V-D1 | The repository `danh-tc/sk-dice-hypertension` is **public** (GitHub API `private: false`). It contains the paper, the author's handle and the protocol. This affects anonymity and makes the Data and Code Availability statement inaccurate ("will be made publicly available"). Default branch is still `claude/project-thread-neopry`. |
| WARNING | V-R5 | "roughly 3.3–3.5 times fewer" evaluations. Pooled ratios are 3.32 (J) and 3.44 (I), so "3.3–3.4 times as many for SK-DiCE"; per-cell ratios span 3.1–4.0. |
| WARNING | V-P5 | E1 is defined in the protocol (00 §8.1) for **both** DiCE Random and DiCE Genetic; the paper defines E1 as the SDR of DiCE Random only. Decision rules use both generators (Narrowed), so the paper's wording is a simplification, not a change of result. |
| WARNING | V-S3 | "post-hoc sparsity neither added nor removed shortcuts" is an individual-level claim; the evidence is aggregate (all differences within ±0.004, equivalent). |
| WARNING | V-S2 | "no CF lost validity under the range check" is true but rests on 0–5 range-violating primary CFs per cell. |
| WARNING | V-S1 | Two J DiCE Genetic XGB cells had enough K2-only CFs (n = 42, 55) for an SDR_ON estimate; the paper reports only "too few in most cells". |
| WARNING | V-P3 | Deviation #1 (XPT zero fix) was found by looking at G1 output. "all before the affected results were seen" is accurate for CF results but should say so. |
| WARNING | V-L1 | Literature: Asael et al. already **re-check the label after projection** inside their generator; SAFER (XAI-KG@ISWC 2026) and Kanamori et al. (recourse with missing values) are adjacent and not cited. No direct overlap found. |

Everything else that was checked passes (details below).

## 1. Evidence-to-claim audit

Evidence paths are relative to the repository root. "lo_sim" = simultaneous 99.17% bound.

### 1.1 RQ1

| ID | Manuscript claim (location) | Evidence | Population | Status |
|---|---|---|---|---|
| E-1 | SDR of DiCE Random 51.7–77.7% (J), lower bound ≥ 45.7% (abstract; Table 3 E1; §5.1) | `reports/g3/E1_sdr_off.csv` rows `dice_random`: est 0.5167–0.7769; lo_sim min 0.4575 (xgb median) | queries with a primary CF; n = 251 (RF) / 509 (XGB) per cell | PASS |
| E-2 | 55.0–77.3% on I; lower bounds 0.459–0.660 | `reports/g6/E1_J_vs_I.csv`; `reports/g6/g3_I/E1_sdr_off.csv`: est 0.5500–0.7727; lo_sim 0.4594–0.6599 | n = 88 / 260 | PASS |
| E-3 | lower bounds 0.457–0.707 (J) | same file: lo_sim 0.4575–0.7072 | — | PASS |
| E-4 | Strong on J, Replicated on I | `reports/g3/g3_summary.json`; `reports/g6/g6_summary.json`; rule in `scripts/g3_analyze.py` (`STANDARD`, Strong/Narrowed/HOLD) | frozen rule 00 §10.1, §10.5 | PASS |
| E-5 | zero encoding 54–69% (J) | E1_sdr_off.csv: zero 0.540 (XGB), 0.693 (RF) | — | PASS |
| E-6 | NaN − zero +0.084 [0.007, 0.159] RF; +0.067 [0.011, 0.122] XGB (J) | `reports/g3/secondary_contrasts.csv` rows `SDR_OFF nan - zero` | paired, 95% CI; J only | PASS (J only, as stated) |
| E-7 | DiCE Genetic 1.5–4.0% (J), 4.3–18.8% (I) | E1 files, rows `dice_genetic` | n differs per cell (200–451 J; 66–237 I) | PASS. Note: Genetic coverage is 0.80–0.90 (J) and 0.75–0.91 (I), so its SDR rests on fewer queries; the brief asks to read SDR with coverage |
| E-8 | candidate level: 85–91% of K1-only, desired-class candidates lose it after reset (J) | `reports/g3/mechanism_candidate_flip.csv`, column `induced_among_flipped_off_only` 0.847–0.908 | all evaluated candidates in the DiCE Random ledger log (53.5k–113.6k per cell), J only | PASS (J only; paper says so) |
| E-9 | strictly closer valid alternative in 55–77% (J) | `reports/g3/mechanism_shortcut_cost.csv`, `share_strictly_closer_semantic_valid` 0.553–0.770 (dice_random) | queries whose DiCE Random primary CF is a shortcut (146–309 per cell) | PASS |
| E-10 | 60–86% (I) | `reports/g6/g3_I/mechanism_shortcut_cost.csv`: 0.601–0.855 | 62–154 per cell | **FAIL**: should be 60–85% |
| E-11 | alternatives are prediction-valid and strictly closer under Eq. 3 | `src/sk_dice/ledger.py:119–132` (`incumbent`, p < 0.5 and in V), `scripts/g3_analyze.py:308–321` (`sem_incumbent_l1 < primary_l1 − 1e-9`) | evaluated candidates within budget (ledger log), not returned CFs | PASS. The paper should say "evaluated candidates", not "the generator's own log" only |
| E-12 | median switched-on values 2–4 days, 121–221 min, 11–15 cig/day (J) | mechanism_shortcut_cost.csv (dice_random) | shortcut primary CFs, J | PASS. I values exist (1–3 days, 154–305 min, 2.5–36 cig) but are not reported |
| E-13 | kNN AUROC 0.63–0.94 (J), 0.60–0.95 (I); flags 0–19% (J), 0–12% (I) | `reports/g3/knn_detection.csv`, `reports/g6/g3_I/knn_detection.csv` (variant `gower`) | **primary CFs of DiCE Random + DiCE Genetic pooled** (n_cf 451–960 J; 154–497 I) | numbers PASS; population **FAIL** (V-K1) |
| E-14 | k = 1 gives partial detection in two NaN cells on both cycles; no setting reaches full detection | knn_detection.csv `gower_k1` rows rf/xgb NaN = `partial`; no `detects` label; frozen labels 00 §7.3 and `scripts/g3_analyze.py:356–366` | per variant | PASS. "Partial" = neither frozen "detects" nor "does not detect" criterion; "full detection" should be called "detects" (frozen label) |
| E-15 | reset gives identical predictions on all factual records, 60 models, max diff 0 | `reports/g3/p1_check.csv` (30 rows, max_abs_diff 0, n_rows 5083), `reports/g6/g3_I/p1_check.csv` (30 rows, 0, 5402) | full cohorts | PASS |

### 1.2 RQ2

| ID | Claim | Evidence | Population | Status |
|---|---|---|---|---|
| E-20 | SK-DiCE − Random matched SVC +61.7 to +82.9 pp; better 6/6 both cycles; lower bound ≥ 0.553 (J), 0.539 (I) | `reports/g5/E2.csv`, `reports/g6/E2_I.csv` (`svc_primary`, `band_sim`) | all queries, B = 1600 | PASS |
| E-21 | coverage difference 0 [0, 0] every cell | same files, `coverage` rows | — | PASS |
| E-22 | Table 4 coverage/SVC ranges | `reports/g5/cells.csv`, `reports/g6/cells_I.csv`; checked in v2.2 with `scripts/g7_coverage_table.py` | B = 1600 | PASS |
| E-23 | SK-DiCE − Filtering SVC +0.057 [0.042, 0.073] (J), better 5/6, equivalent 1/6 | `reports/g5/secondary_contrasts.csv` (row `all`, B 1600; per-cell `band95`) | pooled queries, 95% CI | PASS. Note: SVC difference equals the coverage difference (Filtering finds no CF for 2–7% of queries on J and 0–5% on I); the gain is a coverage gain |
| E-24 | +0.035 [0.022, 0.052] (I), equivalent 1/6, inconclusive 5/6 | `reports/g6/secondary_I.csv` | pooled | PASS |
| E-25 | +146 [144, 148] evaluations on both cycles | `reports/g5/cosuccess_proximity_knn_evals.csv` (`used_meandiff` 146.04 [144.04, 148.00]); `reports/g6/cosuccess_I.csv` (146.21 [144.14, 148.10]) | **co-successful queries** (J 2,149; I 1,007) | PASS |
| E-26 | "roughly 3.3–3.5 times fewer" | mean used: J 208.9 vs 62.8 (3.32×); I 206.1 vs 59.9 (3.44×) | co-successful | WARNING (V-R5) |
| E-27 | distance difference +0.244 [0.212, 0.276] (J), +0.273 [0.225, 0.323] (I) | same cosuccess files | co-successful | PASS |
| E-28 | median vigorous-work minutes 235 (SK-DiCE) vs 150 (Filtering) | `reports/g5/distribution_diagnostics.csv` (cited in `paper/claims_evidence.md` B11) | evaluated candidates, J | PASS (not re-derived in this audit beyond the claims matrix) |
| E-29 | ablation: SK − K1-only +0.055 to +0.247, better 6/6; SK − K1+K2 ≤ 0.014, equivalent 6/6 | `reports/g5/secondary_contrasts.csv` | J only | PASS. No isolated K2 contrast exists; the K2 effect cannot be separated from K3 in the first contrast |
| E-30 | budget: only B = 100 binds; SK − Filter +0.017 [0.001, 0.034] equivalent | secondary_contrasts.csv rows B 100 `all`; `reports/g5/budget_curves_pooled.csv` (at B = 100, SK-DiCE coverage 0.957, Filtering 0.939) | J only | PASS. Coverage at B = 100 is below 1, so equivalence must not be read as high absolute coverage |
| E-31 | DiCE Random usually stops after 205–215 evaluations | cosuccess file: mean used Random matched 205.0–214.8; median 205 | J | PASS (consistent with the dice-ml stopping rule in §2.1: two sweeps of 100 rows plus a final re-score of ≤ 4 CFs) |
| E-32 | E2 better in all cells without pregnant participants and keeping DBP = 0 | `reports/g5/sens_nopreg_E2.csv`, `sens_dbp0keep_E2.csv` (6/6 better; 0.583–0.802, 0.625–0.809) | J only | PASS |
| E-33 | E2 better with observed K3 ranges | `reports/g5/sens_k3obs_E2.csv` has **0 rows**; `reports/G5_comparative_evaluation.md:124` says identical to main run | J only | **FAIL** (V-S7) |
| E-34 | post-hoc sparsity: differences within ±0.004, equivalent | `reports/g5/secondary_contrasts.csv` (`dice_random − dice_random_m`, J ±0.002); `reports/g6/secondary_I.csv` (I ±0.004 on violation; SDR diff 0) | aggregate | WARNING (V-S3) |
| E-35 | patched Genetic SDR 1.5–5.6% | `reports/g5/sens_genetic_patched.csv` | J only | PASS |
| E-36 | K2-only CFs too few (< 30) in most cells (J), all cells (I) | `reports/g3/sdr_by_cell.csv`, `reports/g6/g3_I/sdr_by_cell.csv` (`SDR_ON_insufficient_n`) | identifiable cells only (zero encoding not identifiable) | WARNING (V-S1) |
| E-37 | range check: no CF lost validity | sdr_by_cell.csv `n_DOM_inc` 0–5, `n_DOM_dep` 0 | primary CFs | WARNING (V-S2) |

### 1.3 Setup (Table 2)

| ID | Claim | Evidence | Status |
|---|---|---|---|
| E-40 | 5,083 (J) and 5,402 (I) adults | `reports/G1_data_knowledge_audit.md:36`; `p1_check.csv` n_rows | PASS |
| E-41 | AUROC 0.72–0.76 (J), 0.72–0.77 (I) | `reports/g2/model_metrics.csv` 0.724–0.764; `reports/g6/model_metrics.csv` 0.716–0.769 | PASS |
| E-42 | queries/people 251/175, 509/379 (J); 88/65, 260/203 (I) | `reports/g3/query_participant_counts.csv`; `reports/g6/g3_I/query_participant_counts.csv` | PASS |
| E-43 | KD-tree setup rows 3,558 (J), 3,781 (I), not counted | `reports/G7_manuscript_preparation.md` §9 item 3 (log check 111/111, 60/60); `src/sk_dice/ledger.py` `setup()` | PASS |
| E-44 | label: mean SBP ≥ 140 or DBP ≥ 90 over available readings; DBP = 0 treated as missing | protocol 00 §4.3; Table 2 does **not** state the DBP = 0 rule or the exclusion order | WARNING (missing detail; brief 5.6) |

## 2. Implementation audit

### 2.1 Discrepancies

| ID | Manuscript text | Implementation | Status |
|---|---|---|---|
| V-I1 | "DiCE Random draws candidates uniformly within the training range in batches of 100 and stops once it has found four prediction-valid candidates." (§3.3) | dice-ml 0.12 `dice_random.py::_generate_counterfactuals` (checked from the released wheel): draws **one** set of 100 random values per feature; starts from 100 copies of the query; in sweep *t* it overwrites one randomly chosen mutable feature per row with its random value (changes accumulate); scores all 100 rows each sweep; stops after **at least two** sweeps once ≥ 4 unique valid rows exist; at most one sweep per mutable feature (19 here); if more than 4 valid rows exist it returns a **random sample of 4**; it then re-scores the returned rows. Our ledger counts every scored row, so 1,600 = 16 sweeps | **FAIL**: the description is not wrong in spirit (100-row batches, stop at 4) but omits the accumulation of changes, the two-sweep minimum and the random sub-sampling of returned CFs |
| V-I2 | primary CF = closest of the returned CFs | `src/sk_dice/cf_eval.py`; returned CFs are a random 4 of all valid rows found (V-I1) | PASS for the definition. Author decision: whether to state the random sub-sampling as a documented implementation fact (it is not a tested explanation of why closer alternatives were not returned) |
| V-I3 | prediction-valid p < 0.5 | DiCE's own validity test is p ≤ 0.5 (`explainer_base.py::decide_cf_validity`); the harness keeps only states logged with p < 0.5 (`ledger.verified`) | PASS (reported metrics use p < 0.5; exact ties at 0.5 would be dropped as unverified) |
| V-I4 | Filtering: rejected candidates never scored, not counted | `ledger.py::evaluate` (`accept_fn`, `rejected`, p = 1.0) | PASS |
| V-I5 | rows past the cap get a non-valid score, no model call | `ledger.py::evaluate` (p = 1.0, `unevaluated`, `post_cap_rows`; guard raises `GeneratorStalled` after 100,000 rows) | PASS |
| V-I6 | Algorithm 1 steps, order, K1/K2/K3, sampling, memo, random stream | `src/sk_dice/generators.py:191–268` (`KnowledgeMap`): order = PAQ days, minutes per group, SMK_STATUS (parent SMQ020), SMD650 (active iff SMK_STATUS == 2 and SMQ020 == 1, using the repaired status); K1 → 0; K2 if value 0; K3 if not integer in domain; integer uniform on domain ∩ [ceil(train min), floor(train max)], fallback full domain; smoking status uniform {1, 2}; memo by `state_key` (1e-4); `default_rng([seed, 63])` | PASS |
| V-I7 | "Output: a semantically valid candidate" | true for full SK-DiCE; ablations K1-only and K1+K2 are not guaranteed valid | PASS (Algorithm is for full SK-DiCE). The output is not necessarily prediction-valid; Algorithm 1 should say so (brief 5.5) |
| V-I8 | returned SK-DiCE CFs are repaired | `generators.py:177–179` maps DiCE's returned raw rows through the same memoised map | PASS |
| V-I9 | shared seed, ranges, settings; post-hoc off for matched | `generators.py:149–164` (`MATCHED`, `posthoc_sparsity_param=None`, seeds); seed = seed·10^6 + SEQN (00 §6) | PASS |
| V-I10 | distance Eq. 3: canonical, mutable only, range = train max − min, zero → 1, smoking indicator | `src/sk_dice/space.py` (checked in v2.2) | PASS. Canonical space is independent of the model encoding; the paper should say so (brief 5.6) |
| V-I11 | reset encodes every inactive child as N/A; other features unchanged | protocol 00 §3.3 `off_mask`; `src/sk_dice/shortcut.py` (OFF_dep = K1 inconsistency and p_off ≥ 0.5) | PASS |
| V-I12 | fill check sets a missing active answer to 0 | `on_literal`, literal 0 / all-zero one-hot (00 §3.3); not identifiable under zero (P3) | PASS. It is a diagnostic literal, not a semantic repair |
| V-I13 | smoking status derived | `src/sk_dice/data.py:160–162`: 0 if never smoked (SMQ020 = 2), 1 if SMQ040 = 3 (not at all), 2 if SMQ040 ∈ {1, 2}; SMD650 kept only if current | PASS |
| V-I14 | bootstrap by person, 2,000 resamples, Bonferroni | `src/sk_dice/stats.py` (`cluster_weights`, SEQN) | PASS |
| V-I15 | SDR undefined when Q = 0 | `stats.ratio_ci` returns NaN when the denominator is 0 (`stats.py:28`); no cell has Q = 0 | PASS |
| V-I16 | kNN distance and threshold | `scripts/g3_analyze.py:116–137, 337–366`; Gower-type L1 in encoded space, k = 5, τ95 from factual test rows of the same model | PASS for the method; population FAIL (V-K1) |
| V-I17 | cosuccess table `n_queries` column | `scripts/g5_analyze.py:211` counts long-table rows, which exceeds the number of queries on J (875 vs 251) because several runs share B = 1600; estimates use `n_cosuccess` and are unaffected | WARNING (report artefact only; not used in the paper) |
| V-I18 | model evaluations are not total cost | ledger counts only `predict_proba` rows; rule checks, repairs, KD-tree setup and wall-clock time are outside | PASS; paper should say it explicitly (brief §3.8) |

## 3. Protocol audit

| ID | Item | Evidence | Status |
|---|---|---|---|
| V-P1 | Freeze: v1.0, tag `protocol-v1.0`, commit `6c495335…`, 2026-12-15; tag created on the author's machine | `protocol/DEVIATIONS.md` row 0; `protocol/00_FROZEN_PROTOCOL.md` §13 | PASS |
| V-P2 | RQs | 00 §2: RQ1 "To what extent do counterfactual explanations exploit structural missingness-induced semantic shortcuts?"; RQ2 "How effectively can knowledge-guided counterfactual generation **mitigate** semantic shortcuts under comparable search budgets?". Paper RQ1 is an editorial rewording with the same meaning; paper RQ2 says "**remove**" | RQ1 PASS (document the rewording); RQ2 **FAIL** |
| V-P3 | Deviations and timing | #1 loader fix: found when viewing G1 output, fixed before evaluating G1 (before any CF); #2 stall guard and 1e-4 state identity: before any real-data run; #3 GeCo dropped: author decision ("not needed"), before any CF result | PASS for content; WARNING on wording of #1. GeCo was dropped by author decision, not for technical infeasibility; the paper should not suggest otherwise |
| V-P4 | Main experiments separate from exploration | 00 header and §11 (no reuse of outputs, models or queries; J informed the design; I unused) | PASS |
| V-P5 | E1, E2, thresholds, decision rules | 00 §8.1, §8.3, §10.1; `configs/protocol_v1.yaml`; `scripts/g3_analyze.py`, `scripts/g5_analyze.py::band` | PASS; WARNING on E1 scope (protocol E1 covers both standard generators) |
| V-P6 | Planned vs exploratory analyses | kNN, ablation, budget, sensitivities, post-hoc, encoding contrasts, mechanism metrics are planned secondary/descriptive analyses (00 §7.2–7.3, §8.2). Nothing reported in the paper is post-hoc except the cross-cycle "Replicated" G6 rule, which is also frozen (00 §10.5) | PASS |
| V-P7 | Protocol title differs from the new title | 00 header gives the old title as "đã chốt" (fixed) | Not a protocol deviation (title is not an endpoint); record the author-approved change in DEVIATIONS or the revision log |
| V-P8 | Frozen kNN rule for "partial" uses cross-variant disagreement (00 §7.3 last bullet) | implemented in `g3_analyze.py:362–366` | PASS |

## 4. Literature audit (targeted novelty check)

**Search scope (2026-12-16):** web search (extended mode) and full-text reading of arXiv/CEUR pages where available. Queries covered: structural missingness and skip patterns in CF explanations; validity after constraint repair/projection; dependency-aware recourse and structural zeros; "semantic shortcut" in tabular CFs; CF explanations on NHANES or survey data; recourse with missing values. Earlier audits in `reports/G7_manuscript_preparation.md` §2 and `protocol/01_literature_matrix.md` were reused.
**Limits:** no systematic Scopus, ACM DL or IEEE Xplore search (ACM DL blocks automated access; Crossref API is blocked in this environment). One relevant thesis (DiVA, "Constraint Preservation in Counterfactual Explanations") could not be fetched. The audit cannot support a "first" claim.

| Work | Accessed | What it does | Overlap with this paper | Class |
|---|---|---|---|---|
| Asael, Deutch, Frost, Gilad. Realistic CF explanations via denial constraints. KDD '26 (arXiv 2608.26335) | full text (HTML) | Perturb (DiCE) and project onto DC-consistent tuples; **a projected tuple is kept only if the classifier still gives the desired label**, else it is perturbed again; reports DC-violation rates of DiCE (55.9–100%) | Re-evaluates prediction after repair, as part of generation. Does **not** report how often projection removes validity, does not treat N/A or skip logic, does not compare with simple filtering | **Partial methodological overlap** (must be acknowledged accurately) |
| Schleich et al. GeCo. PVLDB 14(9), 2021 | earlier audit | PLAF constraints and feature groups inside the search; active-domain sampling | Knowledge-guided generation; no dependence measure; no N/A | Partial (mitigation side) |
| Leofante, Neider, Yalçıner. CF methods on incomplete inputs. xAI 2026, CCIS 3180 | earlier audit + arXiv 2604.08004 | Missing-at-random inputs, imputation | Ordinary missingness, not structural N/A | Adjacent |
| Kanamori, Takagi, Kobayashi, Ike. Algorithmic recourse with missing values (arXiv 2304.14606, preprint, v2 2024) | full text (HTML) | Recourse when inputs are MCAR/MAR/MNAR; validity checked against the true instance | Ordinary missingness; no skip logic or dependency constraints; **not cited** | Adjacent (consider citing) |
| Ashrah et al. SAFER: semantic assessment of feasible explanations. XAI-KG@ISWC 2026, CEUR Vol-4318 paper 6 | full text | SHACL/SPARQL rules detect cross-feature inconsistencies in DiCE and ActionRules CFs (German Credit, COMPAS) | Detects inconsistent combinations; no dependence test; no missingness; **not cited** | Adjacent (close in spirit; consider citing) |
| Mitra et al. Structured missingness. Nature MI 5, 2023 | earlier audit | Concept of structured missingness | Concept only, no CFs | Adjacent |
| Thieu. Knowledge-guided CFs for diabetes risk. IJMI 219, 2026 | earlier audit | Direction-of-change knowledge for DiCE on BRFSS | Feasible-but-undesirable states vs impossible records | Adjacent |
| Liao et al. Structure-aware robust CFs via conditional Gaussian network classifiers (arXiv 2602.08021) | full text | DAG feature dependencies inside the classifier | No applicability/N/A, no repair-dependence test | No relevant overlap |
| Kostrzewa et al. CFs under concept drift (arXiv 2605.17651); Christodoulou & Sun, ML uncertainty and CF robustness (arXiv 2602.00063) | full text | Validity loss from model change or noise | Different mechanism | No relevant overlap |
| DANCE, PACE, FCx, TabSODA, CoDeC | earlier audit (G7 §2) | Knowledge/constraint-guided generation; skip-aware imputation without CFs | Mitigation side or no CFs | Adjacent |

**Specific questions from the brief:**
- *Repairs inconsistent CFs and re-evaluates prediction validity?* Yes, Asael et al. (inside generation). Not reported as a rate.
- *Quantifies prediction validity lost after constraint restoration?* Not found.
- *Studies structural missingness / skip logic in CFs?* Not found (TabSODA studies skip logic for imputation only).
- *Comparable diagnostic endpoint (SDR)?* Not found.
- *Distinguishes inconsistency from dependence on it?* Not found explicitly; Asael's projection loop implies the issue but does not measure it.

**Conclusion:** no direct overlap found within the searched scope. The contribution is best stated as "we measure how often prediction validity depends on the violation (SDR) in a setting with structural N/A, and replicate it on a second cycle". The Related Work must state that Asael et al. re-check the label after projection, so the paper's gap sentence ("they do not measure how often a CF's validity depends on the violation") stays accurate but must not imply that nobody re-evaluates validity after repair. No "first" claim.

## 5. Bibliography verification

12 entries in `paper/latex/references.bib`; all cited; bibtex 0 warnings. Metadata was verified against Crossref and publisher pages on 2026-12-15 (`reports/G7_manuscript_preparation.md` §7). This audit re-checked Asael (author order Asael, Deutch, Frost, Gilad; confirmed on the arXiv HTML) and the CFP. Crossref could not be re-queried (host blocked).

| Entry | Status |
|---|---|
| mothilal2020dice, schleich2021geco, deoliveira2021benchmark, rasouli2024care, pawelczyk2021carla, pawelczyk2022adversarial, mitra2023structured, thieu2026diabetes | PASS (G7 §7) |
| asael2026denial | PASS (author order rechecked) |
| leofante2027incomplete | PASS (CCIS 3180 pp. 62–75; online 2026, print year 2027: keep "2027" as Springer lists it) |
| cdc2015nhanes, cdc2017nhanes | PASS; accessed date "15 Dec 2026" must be updated if links are re-checked |
| Missing candidates | Kanamori et al. (preprint) and SAFER (CEUR 2026): optional, author decision |

## 6. Formatting and compliance (RAIDS 2027 and Springer)

| Item | Requirement (source) | v2.2 | Status |
|---|---|---|---|
| Page limit | Short paper 6–11 pages; appendices, references and acknowledgements excluded; "each page over the limit costs an extra charge" (RAIDS CFP, read 2026-12-16) | 13 pages total; main content p.1 to about 2/3 of p.11 (≈ 10.6 pages); Acknowledgments, Disclosure and References p.12–13 | PASS |
| Abstract | 150–250 words (`paper/latex/samplepaper.tex:42`); no footnotes | 218 words (text only) | PASS |
| Headings | numbered 1st/2nd level, capitalised; run-in 3rd level (Springer guideline lines 95–110) | Section titles capitalised; run-in result headings are full sentences | WARNING (acceptable; Springer may re-capitalise) |
| Captions | figures below, tables above, 9 pt | yes | PASS |
| Algorithm | not covered by Springer guideline; ruled float with caption on top (`float` package) | — | WARNING (document as kit discrepancy) |
| Equations | numbered, editable, black | 3 numbered, LaTeX | PASS |
| Colour | "no colour in text, tables or equations" | colour only inside figures (Okabe–Ito); Fig. 1 has a vermilion label inside the TikZ figure | PASS |
| Figure lettering | ≥ 6 pt | Fig. 3 scaled to 0.85 (≈ 6.35 pt); Fig. 1, 2 at \scriptsize | PASS |
| Alt text | required for all figures, tables, images (CFP; Springer guideline §3) | `paper/latex/alt_text.md` covers Fig. 1–3, Algorithm 1, Tables 1–4 | PASS |
| Bibliography | splncs04 | yes | PASS |
| Declarations | Acknowledgments and Disclosure of Interests as 3rd-level 9 pt headings | `\subsubsection*` (kit 2.20 has no `credits` environment) | WARNING (kit discrepancy) |
| Appendix | placed before references, headed "Appendix", referred to in text (Springer guideline lines 417–424) | none | n/a (relevant if material is moved) |
| Anonymity | anonymised PDF | PDF metadata has no author/title; text anonymous. **The GitHub repository is public** and contains the paper | WARNING (V-D1) |
| Fonts | embedded | 24/24 embedded | PASS |
| AI use | document LLM use in Acknowledgements (CFP) | Claude only (verbatim author text) | Author decision (brief asks to check Claude, ChatGPT and other tools) |
| Compile | — | 0 LaTeX warnings, 0 overfull; 1 underfull vbox (float page 7); 2 underfull hbox in bibliography | PASS |

**Kit discrepancies to document:** llncs.cls 2.20 (2018) vs current Springer kit (`credits` environment for declarations); no algorithm style in the kit (we use `float`); CFP page counting excludes acknowledgements, while the Springer guideline does not discuss page counting.

## 7. Unresolved scientific concerns

1. The kNN population error (V-K1) also sits in the author brief; the revision must follow the implementation, not the brief.
2. DiCE Random returns a random 4 of all valid rows found (V-I1). This is directly relevant to the "closer valid alternatives" result. It is a code fact, not a tested causal explanation; stating it needs an author decision (brief: "do not infer why").
3. The K3 observed-range sensitivity has no saved result and no discriminating power. Either remove it from the paper or describe it as non-informative and regenerate the CSV (re-running the analysis script needs author approval).
4. Filtering's SVC gap to SK-DiCE is entirely a coverage gap; the revised text should say "found a CF less often" rather than imply lower semantic quality.
5. Repository visibility and Data Availability (V-D1) must be settled before submission.
