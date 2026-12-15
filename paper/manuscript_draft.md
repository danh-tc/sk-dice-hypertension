# Semantic Shortcuts in Clinical Counterfactual Explanations: A Knowledge-Guided Study of Structural Missingness

> **Đã thay bằng `paper/latex/main.tex` (v0.2, LNICST).** File này chỉ giữ để đối chiếu.

*Draft v0.1 for author review (G7). This draft follows protocol v1.0 together with DEVIATIONS #2 and #3. Every number is traceable to `paper/claims_evidence.md`. Page limit and template still need to be confirmed for RAIDS 2027.*

---

## Abstract

Health survey records contain structural missingness. A follow-up question, such as how many days a person does vigorous work, is skipped by design when the gating answer is "no". Standard counterfactual (CF) generators treat such items as ordinary numeric features. They can therefore return records that could never be produced by the questionnaire.

We ask whether these inconsistent records are merely cosmetic, or whether the CF's validity actually depends on them. We call the second case a *semantic shortcut*. We measure it with a controlled diagnostic: the inapplicable answers are reset to structural N/A, and the same, unchanged model is queried again.

On NHANES 2017–2018, with two tree ensembles, three encodings of structural N/A, and a frozen analysis protocol, the setup is as follows:
- We counterfactually explain 760 high-blood-pressure predictions per encoding.
- Between 51.7% and 77.7% of the CFs returned by DiCE Random lose their target class under this diagnostic. The simultaneous 99.17% lower bound is at least 45.7% in all six classifier–encoding cells.

The finding replicates on the independent 2015–2016 cycle, with rates of 55.0–77.3% and lower bounds of at least 45.9%. A k-nearest-neighbour plausibility check at its 95th-percentile threshold flags at most 19.2% of shortcut CFs. In most affected queries, the generator had already evaluated a closer semantically valid CF.

Using codebook knowledge in the generator, either as a constructor or as a filter on the same base sampler, removes the shortcut. Against the unconstrained sampler, it raises semantic-valid coverage by 62–83 percentage points without loss of coverage, on both cycles.

A small coverage advantage of the constructor over filtering on the first cycle was not consistently replicated. Its higher evaluation cost and larger CF distance persisted on both cycles.

## 1. Introduction

Counterfactual explanations answer the question "what would have to change for the model to decide otherwise?" [Mothilal et al. 2020]. In clinical screening they are attractive because they read like lifestyle advice. Tabular health data, however, are rarely a flat vector of independent numbers.

National health surveys use *skip patterns*:
- A respondent who answers "no" to "Do you do vigorous-intensity work?" is never asked on how many days, or for how many minutes.
- The skipped items are *structurally not applicable*. They are not unknown values [Mitra et al. 2023].

Whatever a modelling pipeline puts in their place (zero, a median, or a native missing value) is an encoding decision, not a measurement.

Prior work has shown that standard CF generators often produce records that violate data constraints [Asael et al. 2026; Schleich et al. 2021]. A violated constraint alone, however, does not tell us whether the explanation is wrong. The model may flip for reasons that have nothing to do with the impossible part of the record.

We therefore separate two questions:
- Is the CF inconsistent with the questionnaire? This is a record-consistency check.
- Does the CF's *validity* depend on that inconsistency? This is the question we study.

We call the latter a **semantic shortcut**. The CF reaches the desired class by passing through a record state that the questionnaire cannot produce, and the same model returns the original class once that state is replaced by its structural N/A value.

The term is related to, but different from, *shortcut learning*. Here the model is fixed, and the shortcut is taken by the *search procedure* that produces the explanation.

**Contributions.** Under a prospectively frozen protocol, we:
1. Quantify semantic shortcuts in DiCE counterfactuals for a hypertension screening task built on NHANES physical-activity and smoking skip patterns. The measurement covers two tree ensembles and three N/A encodings, and is replicated on an independent survey cycle.
2. Analyse the mechanism:
   - how often shortcut CFs are chosen even though a closer semantically valid CF was available;
   - which encoding and generator settings make them more common;
   - whether a standard kNN plausibility check would catch them.
3. Use a knowledge-guided variant of DiCE, *SK-DiCE*, only as a verification tool. On the same base sampler and budget as DiCE Random and as DiCE-plus-filtering, it shows that the shortcut is removable with codebook knowledge, and at what cost.

We do not propose SK-DiCE as a new or superior CF algorithm. Knowledge-guided generation has substantial prior art [Schleich et al. 2021; Asael et al. 2026].

## 2. Problem setting

**Canonical space.** Each record has the following parts:
- immutable features: age, sex, and ever-smoked (SMQ020);
- free features: BMI and sedentary minutes (PAD680);
- six dependency groups.

Five dependency groups cover physical activity: vigorous work, moderate work, transport, vigorous recreation, and moderate recreation. Each has a yes/no parent, a days child, and a minutes child (15 PAQ items). The sixth group is a nested smoking chain:
- SMK_STATUS (former or current) is asked only if SMQ020 = 1;
- cigarettes per day (SMD650) is asked only for current smokers.

A child is *active* when its own condition and the conditions of all its ancestors hold. Otherwise its value is the structural N/A symbol ⊥. Children have codebook domains: days in [1, 7], minutes in [10, 1439], and SMD650 in [1, 95].

**Rules.** The validator V applies three rule types:
- **K1:** an inactive child is ⊥.
- **K2:** an active child is not ⊥.
- **K3:** an active child lies in its domain.

A CF is *semantically valid* if it satisfies V. This is record consistency with the CDC codebook, not clinical feasibility or actionability.

**Shortcut dependence.** Let x′ be a prediction-valid CF, that is, the model assigns it the desired class (p < 0.5). x′ is **OFF-inconsistent** if some inactive child is not ⊥. The diagnostic `off_mask` resets every inactive child to ⊥, encoded exactly as the pipeline encodes a real skipped item, and re-queries the same model. x′ is **OFF-dependent** if it is OFF-inconsistent and the masked record has p ≥ 0.5.

We define:
- **SDR_OFF**: the share of returned (primary) CFs that are OFF-dependent.
- **ON-dependence**: the analogous rate for active children set to ⊥.
- **DOM-dependence**: the analogous rate for out-of-domain values, projected back into the domain.

No model is retrained for any diagnostic.

## 3. Study design

**Status of the protocol.** The protocol, analysis code, thresholds and decision rules were frozen (tag `protocol-v1.0`) before any confirmatory run. However, the design was informed by earlier exploratory experiments on the 2017–2018 cycle. Results on that cycle are therefore a frozen-protocol replication of exploratory findings. The 2015–2016 cycle, which was never used in exploration, is the most independent test.

**Data and task.**
- **Cycles:** NHANES 2017–2018 (J; n = 5,083 adults) and 2015–2016 (I; n = 5,402). Each cycle is analysed separately; data are never pooled and models are never transferred.
- **Label:** measured high blood pressure, defined as mean systolic ≥ 140 mmHg or mean diastolic ≥ 90 mmHg over the available auscultatory readings. Medication is not considered.
- **Features:** 22 canonical features.

**Models.**
- **Classifiers:** random forest (100 trees, minimum leaf size 5) and XGBoost (120 trees, depth 3).
- **Encodings of ⊥:** zero, median, and native NaN.
- **Seeds:** 5.
- This gives 30 models per cycle, with test AUROC of .724–.764 on J and .716–.769 on I.

**Queries.** A query is a test participant predicted positive under all three encodings of the same classifier and seed, sampled up to 200 per classifier and seed before any generator was run:
- J: 251 RF and 509 XGB queries;
- I: 88 RF and 260 XGB queries.

The desired class is "not high". Each generator returns up to four CFs. The *primary* CF is the returned CF closest to the query in canonical L1.

**Generators.** All use dice-ml 0.12. Every model call made during search passes through a budget ledger with a cap of B = 1600 evaluations.

| Generator | Role |
|---|---|
| DiCE Random | Standard baseline |
| DiCE Genetic | Standard baseline |
| DiCE Random matched | DiCE Random with post-hoc sparsity off; the shared base sampler for the comparisons below |
| DiCE + Filtering | Same sampler; candidates violating V are rejected before evaluation |
| SK-DiCE | Same sampler; a knowledge map T repairs each raw candidate before evaluation |

SK-DiCE's map T works as follows:
- inactive children are set to ⊥;
- invalid active children are resampled uniformly within their domain intersected with the training range.

The last three generators therefore differ only in how knowledge is used: not at all, as a filter, or as a constructor.

**Statistics.**
- **Primary endpoints:**
  - E1: SDR_OFF of DiCE Random;
  - E2: the paired difference in semantic-valid coverage (SVC, the share of queries whose primary CF is semantically valid) between SK-DiCE and DiCE Random matched.
- **Confidence intervals:** participant-level cluster bootstrap, 2,000 resamples, with Bonferroni-simultaneous 99.17% intervals over the six classifier–encoding cells.
- **Decision rule for E1 (frozen):**
  - "Strong" if the simultaneous lower bound is ≥ ρ = 0.10 in all six cells;
  - "Narrowed" if at least four cells reach an estimate ≥ ρ with a lower bound > 0.05.
- **Paired contrasts** are classified against an equivalence band δ = 0.05:
  - *better*: the CI excludes 0 and |Δ| ≥ δ;
  - *equivalent*: the CI lies within ±δ;
  - otherwise *inconclusive*.
- **Replication** on I uses the same E1 rule.

## 4. Results: semantic shortcuts (RQ1)

**Table 1.** SDR_OFF of DiCE Random. Each entry is the estimate with its simultaneous 99.17% CI. Coverage is 1.0 in every cell, so the denominator is the number of queries.

| Classifier · encoding | J (2017–18) | n | I (2015–16) | n |
|---|---|---|---|---|
| RF · zero | .693 [.612, .769] | 251 | .716 [.594, .830] | 88 |
| RF · median | .582 [.497, .659] | 251 | .705 [.569, .833] | 88 |
| RF · NaN | .777 [.707, .845] | 251 | .773 [.660, .872] | 88 |
| XGB · zero | .540 [.479, .597] | 509 | .565 [.478, .654] | 260 |
| XGB · median | .517 [.457, .575] | 509 | .550 [.459, .638] | 260 |
| XGB · NaN | .607 [.548, .667] | 509 | .592 [.506, .667] | 260 |
| Frozen decision | Strong (6/6) | | Strong (6/6) | |

**Prevalence.** More than half of the explanations returned by DiCE Random are valid only because of a record state that the questionnaire cannot produce (Table 1). The effect holds:
- under all three encodings, so it is not an artefact of median imputation (zero encoding: .540–.693 on J);
- on both cycles, under the frozen decision rule.

On J, native NaN encoding gave higher rates than zero for both classifiers. The paired difference was +.084 [.007, .159] for RF and +.067 [.011, .122] for XGB. This contrast was not evaluated on I.

**Generator association.** DiCE Genetic produced far fewer shortcut CFs: .015–.040 on J and .043–.188 on I. The two generators differ in initialisation (Genetic starts from a KD-tree over training rows), in evaluation count, and in output selection. We therefore report the difference only as an association.

A variant with DiCE 0.12's mutation bug corrected gave similar rates on J (.015–.056).

**Mechanism.** At the candidate level on J, 85–91% of OFF-only candidates that reach the desired class lose it under `off_mask`. Among queries whose primary CF is OFF-dependent, DiCE's own candidate log contained a semantically valid CF with strictly smaller canonical L1 in:
- 55.3–77.0% of queries on J;
- 60.1–85.5% on I.

The shortcut is therefore not the price of a closer explanation. It reflects how the returned CFs are selected among valid candidates. The children switched on by the shortcut are not marginal values: on J, the median was 2–4 days, 121–221 minutes, or 11–15 cigarettes per day.

**ON- and DOM-shortcuts.** These were rare. ON-only CFs numbered fewer than 30 in most cells (all cells on I), and no CF lost validity under domain clipping. We make no claim about them.

**Plausibility checks.** A Gower-type kNN distance (k = 5) in the model's input space ranks shortcut CFs as less typical:
- AUROC .63–.94 on J;
- AUROC .60–.95 on I.

But at the threshold set by the 95th percentile of factual test rows, it flags only:
- 0–19.2% of shortcut CFs on J;
- 0–12.4% on I.

With k = 1, two NaN-encoded cells reach partial detection on both cycles. Codebook rules detect these CFs exactly. Generic distance-based plausibility, as configured here, does not.

DiCE's default post-hoc sparsity step neither created nor removed shortcuts: all paired differences were within ±.004 and equivalent.

## 5. Results: knowledge-guided verification (RQ2)

**Table 2.** Paired contrasts at B = 1600. Each entry is the estimate with its CI and band.

| Contrast | J | I |
|---|---|---|
| SVC, SK-DiCE − Random matched (E2, simultaneous CI) | +.617 to +.829; lower bound ≥ .553; better 6/6 | +.627 to +.818; lower bound ≥ .539; better 6/6 |
| Coverage, SK-DiCE − Random matched | 0 [0, 0]; equivalent 6/6 | 0 [0, 0]; equivalent 6/6 |
| SVC, SK-DiCE − Filtering (pooled, 95% CI) | +.057 [.042, .073]; better (5/6 cells) | +.035 [.022, .052]; inconclusive (5/6), equivalent (1/6) |
| Model evaluations, SK-DiCE − Filtering | +146 [144, 148] | +146 [144, 148] |
| Canonical L1 of primary CF, SK-DiCE − Filtering | +.244 [.212, .276] | +.273 [.225, .323] |

SVC of SK-DiCE is 1.0 by construction, so it is not evidence of superiority. The meaningful comparison is with the two other uses of the same sampler.

**Against the unconstrained sampler.** Repairing candidates before evaluation raises semantic-valid coverage by 62–83 percentage points on both cycles, with no loss of coverage. Filtering achieves a similar gain: the SVC of the filter is .931–.976 on J and .954–1.000 on I, compared with .171–.383 and .182–.373 for DiCE Random.

**Constructor versus filter.**
- On J, SK-DiCE had a small coverage advantage over filtering (+5.7 points).
- On I, the estimates fell below δ, and five of six cells were inconclusive. "Inconclusive" means that the data do not support either a practically relevant difference or equivalence.
- The advantage was therefore **not consistently replicated**.
- In contrast, two costs replicated on both cycles:
  - filtering needed about 3.3–3.5 times fewer model evaluations, because rejected candidates are not evaluated;
  - filtering returned closer CFs.

The larger distance of SK-DiCE CFs comes from how T fills in an activated child: it resamples uniformly within the domain, which produces longer durations (on J, median vigorous-work minutes 235 vs. 150).

**Further analyses on J (not run on I).**
- **Ablation:** setting inactive children to ⊥ (K1) alone was not enough. Adding K2 accounted for most of the remaining gain, +.055 to +.247 SVC. K3 contributed almost nothing (≤ .014).
- **Budget:** DiCE Random stops at about 210 evaluations, so only B = 100 was binding. At that budget, SK-DiCE and filtering were equivalent (+.017 [.001, .034]).
- **Sensitivity:** E2 remained "better" in all cells when pregnant participants were excluded, when diastolic readings of zero were kept, and when K3 used observed instead of codebook ranges.

## 6. Discussion and limitations

Standard counterfactual search can succeed *because* it leaves the space of records that the data-collection instrument can produce. For skip-pattern items this is common, it is not caught by a typical plausibility threshold, and it is unnecessary: the search had usually seen a closer valid alternative.

The practical message is modest. Once the skip structure is known, encoding it in the generator, as a filter or as a constructor, removes the problem. The simplest option, filtering, was cheaper and gave closer CFs in our setting. The harder part is recognising that the structure must be encoded at all.

**Limitations.**
- **Label:** measured blood pressure only. Antihypertensive medication and survey weights are not used, so results describe the model and sample, not the U.S. population.
- **Scope:** only tree ensembles and only DiCE's Random and Genetic strategies were studied. GeCo [Schleich et al. 2021] was dropped before experiments, so there is no empirical comparison with it (DEVIATIONS #3). GeCo also searches a different domain (the active domain of the data).
- **Validity notion:** semantic validity is record consistency, not clinical feasibility.
- **Diagnostics:** `off_mask`, `on_literal` and domain clipping are specific interventions. They show that validity depends on the inconsistent state. They do not show that every possible repair would fail.
- **Generators:** DiCE 0.12 contains a mutation bug in the Genetic method (we report a patched sensitivity). The role of KD-tree initialisation is an association only.
- **kNN:** the kNN result applies to the configuration tested, including the NaN-mismatch convention of the Gower distance.
- **Protocol:** the protocol was informed by exploratory results on the 2017–2018 cycle.
- **Precision:** RF analyses on the 2015–2016 cycle rest on 88 queries (65 participants) per encoding, so their intervals are wide.

## 7. Reproducibility

The following are available in the project repository:
- the frozen protocol (v1.0), with the two recorded deviations:
  - #2: a stall guard for runaway search after the budget cap, and state identity at 10⁻⁴;
  - #3: GeCo dropped;
- per-gate reports, analysis code and tests;
- query IDs and summary tables.

Raw NHANES files are public and are not redistributed.

## References

*Verified against the protocol's literature audit on 2026-12-15. Open items are noted.*

1. R. K. Mothilal, A. Sharma, C. Tan. Explaining machine learning classifiers through diverse counterfactual explanations. FAT* 2020. doi:10.1145/3351095.3372850
2. M. Schleich, Z. Geng, Y. Zhang, D. Suciu. GeCo: Quality counterfactual explanations in real time. PVLDB 14(9):1681–1693, 2021. doi:10.14778/3461535.3461555
3. A. Asael, N. Frost, A. Gilad, D. Deutch. Realistic counterfactual explanations via denial constraints. KDD 2026, 33–44. doi:10.1145/3770855.3817712 *(author order to be confirmed against ACM DL)*
4. R. Mitra et al. Learning from data with structured missingness. Nature Machine Intelligence 5:13–23, 2023. doi:10.1038/s42256-022-00596-z
5. M. Pawelczyk, C. Agarwal, S. Joshi, S. Upadhyay, H. Lakkaraju. Exploring counterfactual explanations through the lens of adversarial examples. AISTATS 2022, PMLR 151:4574–4594.
6. F. Leofante, D. Neider, M. Yalçıner. Evaluating counterfactual explanation methods on incomplete inputs. xAI 2026, CCIS 3180, Springer. doi:10.1007/978-3-032-45476-8_4 *(pages to be added)*
7. A. Asael, N. Frost, A. Gilad, D. Deutch. CoDeC: Constraints-guided diverse counterfactuals. EDBT 2026 (demo), 712–715. doi:10.48786/edbt.2026.62 *(proposed addition)*
8. CDC/NCHS. NHANES 2015–2016 and 2017–2018 data documentation: DEMO, BPX, BMX, PAQ, SMQ.

*Places where Pawelczyk et al. [5] and Leofante et al. [6] should be cited in the text:*
- [5]: Discussion, where semantic shortcuts are presented as a concrete, codebook-checkable case of off-manifold counterfactuals.
- [6]: Introduction, to contrast structural N/A with the MCAR incompleteness studied there.
