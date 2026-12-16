# Revision matrix: v2.2 → v2.3 (proposed, not applied)

- **Source of Original Text:** `paper/latex/main.tex` at `73be415`; every Original Text was checked by script to occur exactly once in the baseline.
- **Word counts:** same tokenizer for both columns (LaTeX commands removed, each citation/reference/math group = 1 word). "Δ" = revised − original; positive values (flagged ⚠) increase length.
- **Type:** Editorial / Scientific clarification / Unresolved. Status codes as in `master_review_log.md`.

**Net change of the listed edits: +149 words** (before appendix transfers counted in `page_budget.md`).

## M01. Title

| Field | Content |
|---|---|
| Original Text | `Semantic Shortcuts in Clinical Counterfactual Explanations: A Knowledge-Guided Study of Structural Missingness` |
| Identified Problem | Brief 5.1: title should reflect the diagnostic study; "Knowledge-Guided Study" suggests an algorithm study. |
| Revised Text | `When Counterfactuals Rely on Structural Missingness: Semantic Shortcuts in Health Survey Data` |
| Rationale | Author-approved title. Also update \titlerunning (e.g. "Semantic Shortcuts in Health Survey Data"). Protocol title differs: record in revision log. |
| Words (orig → rev, Δ) | 12 → 12 (+0) |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M02. Abstract

| Field | Content |
|---|---|
| Original Text | `Counterfactual (CF) explanations state what would need to change for a model to give a different prediction. Health surveys use skip patterns, so some answers are structurally not applicable: a person who reports no vigorous recreation is never asked for how many minutes. CF generators often violate such data constraints. We ask whether a CF reaches the desired prediction \emph{only because of} the violation, which we call a \emph{semantic shortcut}. We test this by resetting the inconsistent answers to ``not applicable'' and querying the same model again. We study hypertension screening on NHANES 2017--2018 with two tree ensembles, three encodings of ``not applicable'' and a frozen protocol. For DiCE Random, the primary CF was a semantic shortcut for 51.7\% to 77.7\% of queries, with a simultaneous lower bound of at least 45.7\% in all six settings. The result replicated on the independent 2015--2016 cycle (55.0--77.3\%). A nearest-neighbour plausibility check flagged at most 19.2\% of the returned shortcut CFs, and in most cases the generator had already evaluated a closer valid CF. Adding the survey's codebook rules to the generator, as a filter or as a repair step, removed the shortcut; in the tested settings, filtering needed fewer model evaluations. CF evaluation on survey data should test whether validity depends on a violation, not only whether one occurs.` |
| Identified Problem | Brief 5.2 order (problem, gap, method, evidence, mitigation, implication); kNN population is wrong ("returned" → primary CFs); "only because of" overstates (dependence is relative to one reset); classifiers, DiCE and SVC not named; SK-DiCE 100% coverage/SVC missing; "hypertension screening" should be high-BP prediction. |
| Revised Text | `Counterfactual (CF) explanations state what would need to change for a model to give a different prediction. In health surveys, skip patterns make some answers structurally not applicable (N/A): a person who reports no vigorous recreation is never asked for how many minutes. CF generators can break such rules, but a broken rule alone does not show that the explanation depends on it. We call a prediction-valid CF a \emph{semantic shortcut} if it breaks the applicability rule and loses its desired prediction when every inapplicable answer is reset to N/A, keeping all else fixed. The shortcut dependence rate (SDR) is the share of queries whose closest returned CF is a shortcut. We study high blood pressure prediction on NHANES 2017--2018 with random forest and XGBoost models, three encodings of N/A and DiCE, under a frozen protocol. For DiCE Random, the SDR was 51.7--77.7\% across six model--encoding settings and 55.0--77.3\% on the independent 2015--2016 cycle. A nearest-neighbour plausibility check flagged at most 19.2\% of shortcut CFs, and for most shortcut queries the search had already evaluated a closer, rule-consistent, prediction-valid CF. Adding the codebook rules to a matched DiCE Random search, either as a repair step (SK-DiCE) or as a filter, removed the shortcut; SK-DiCE found a rule-consistent CF for every query (100\% semantic-valid coverage), while filtering used fewer model evaluations. Evaluating CFs on survey data should test whether validity depends on a rule violation, not only whether a violation occurs.` |
| Rationale | Every number traced in verification_report §1 (E-1, E-2, E-9/E-10, E-13, E-20–E-25). CI details moved to main text. About 240 words; template limit 150–250 (samplepaper.tex:42). Recount after final edits. |
| Words (orig → rev, Δ) | 218 → 240 (+22) ⚠ |
| Type | Scientific clarification |
| Verification Status | VERIFICATION REQUIRED |

## M03. Intro ¶2

| Field | Content |
|---|---|
| Original Text | `Once the skipped answer is reset, the model flags the person again: the explanation worked only through the inconsistent answer.` |
| Identified Problem | Absolute "only through"; brief 5.3 asks not to imply all inconsistent CFs are shortcuts. |
| Revised Text | `Once the skipped answer is reset, the same model flags the person again: here the explanation depends on the inconsistent answer.` |
| Rationale | Scoped to the example and to the reset. |
| Words (orig → rev, Δ) | 20 → 21 (+1) ⚠ |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M04. Intro ¶3

| Field | Content |
|---|---|
| Original Text | `(the CF reaches the desired class only because of that violation)` |
| Identified Problem | Overstates: dependence is defined relative to the reset intervention. |
| Revised Text | `(the CF loses the desired class when the violation is reset)` |
| Rationale | Matches Eq. 1 and protocol 00 §3.4. |
| Words (orig → rev, Δ) | 11 → 11 (+0) |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M05. Intro ¶3

| Field | Content |
|---|---|
| Original Text | `Unlike in shortcut learning, the model is fixed; the shortcut is taken by the search that builds the explanation.` |
| Identified Problem | Brief 5.3/5.10: do not imply the model plays no role. |
| Revised Text | `Unlike in shortcut learning, we do not study how the model was trained: the model is held fixed, and we ask whether the explanation returned by the search relies on how the model responds to an inconsistent record.` |
| Rationale | Keeps the model in the mechanism (encoding × classifier × search). |
| Words (orig → rev, Δ) | 19 → 38 (+19) ⚠ |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M06. Intro RQ2

| Field | Content |
|---|---|
| Original Text | `How effectively can knowledge-guided CF generation remove semantic shortcuts under comparable search budgets?` |
| Identified Problem | Differs from frozen RQ2 ("mitigate"), protocol 00 §2 (verification V-P2). |
| Revised Text | `How effectively can knowledge-guided counterfactual generation mitigate semantic shortcuts under comparable search budgets?` |
| Rationale | Restores frozen wording. Document RQ1 rewording ("structural missingness-induced semantic shortcuts" → "semantic shortcuts created by structural missingness") as editorial. |
| Words (orig → rev, Δ) | 13 → 13 (+0) |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M07. Intro Contributions

| Field | Content |
|---|---|
| Original Text | `(3) A matched comparison showing that codebook knowledge removes the shortcut, and at what cost. The knowledge-guided DiCE variant used for (3), SK-DiCE, is a verification method, not a new CF algorithm~\cite{asael2026denial,schleich2021geco}.` |
| Identified Problem | Brief 5.3: present contributions positively without defensive statements; brief 4.3 lists six contribution elements (kNN, filtering-vs-repair trade-off missing). |
| Revised Text | `(3) A test of whether a $k$-nearest-neighbour plausibility check detects these shortcuts. (4) A matched comparison of rule-based repair (SK-DiCE) and filtering on the same candidate sampler, showing that the shortcut is avoidable and what each approach costs.` |
| Rationale | Positioning per brief 4.3; SK-DiCE role is stated once in Sect. 3.3. |
| Words (orig → rev, Δ) | 33 → 38 (+5) ⚠ |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M08. Related Work ¶1

| Field | Content |
|---|---|
| Original Text | `These works detect or prevent violations; they do not measure how often a CF's \emph{validity} depends on the violation. We claim no novelty for detecting violations or for using domain knowledge.` |
| Identified Problem | Brief 5.4: remove per-category gap statements; Asael et al. re-check the label after projection (literature audit), which must be acknowledged. |
| Revised Text | `Asael et al.\ keep a projected CF only if the model still gives the desired class, so validity after repair is checked inside their search, but how often projection removes validity is not reported.` |
| Rationale | Accurate description from full-text reading (verification §4). The gap moves to one synthesis paragraph (next row). |
| Words (orig → rev, Δ) | 31 → 34 (+3) ⚠ |
| Type | Scientific clarification |
| Verification Status | VERIFICATION REQUIRED |

## M09. Related Work (end)

| Field | Content |
|---|---|
| Original Text | (new text) |
| Identified Problem | Brief 5.4: one consolidated synthesis at the end. |
| Revised Text | `\paragraph{Position of this study.} Prior work detects rule violations, prevents them during generation, or studies ordinary missing values. We instead measure how often prediction validity depends on a violation of survey applicability rules, using a fixed-model reset, and we compare filtering and repair on one matched sampler. We make no claim of novelty for detecting violations or for using domain knowledge.` |
| Rationale | Replaces the four per-paragraph gap sentences (rows above and below). |
| Words (orig → rev, Δ) | 0 → 61 (+61) ⚠ |
| Type | Editorial (increases words) |
| Verification Status | READY FOR REVISION |

## M10. Related Work ¶2

| Field | Content |
|---|---|
| Original Text | `Mitra et al.\ describe such structured missingness as a separate data property~\cite{mitra2023structured}, but do not study CFs.` |
| Identified Problem | Per-category gap statement. |
| Revised Text | `Mitra et al.\ describe such structured missingness as a separate data property~\cite{mitra2023structured}.` |
| Rationale | Gap moved to synthesis. |
| Words (orig → rev, Δ) | 18 → 13 (-5) |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M11. Related Work ¶4

| Field | Content |
|---|---|
| Original Text | `That work targets states that can exist but should not be recommended; we target states that the survey cannot produce.` |
| Identified Problem | Per-category gap statement. |
| Revised Text | `That work concerns states that can exist but should not be recommended.` |
| Rationale | Contrast moved to synthesis. |
| Words (orig → rev, Δ) | 20 → 12 (-8) |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M12. Sect. 3.1

| Field | Content |
|---|---|
| Original Text | `An inactive child holds the value N/A (structurally not applicable). This gives 22 features.` |
| Identified Problem | Brief 5.5: distinguish immutable, free mutable, root parents, intermediate parents, children; smoking status is derived. |
| Revised Text | `An inactive child holds the value N/A (structurally not applicable). Smoking status (former or current) is derived from the survey answers on current smoking. This gives 22 canonical features.` |
| Rationale | Derivation verified in src/sk_dice/data.py:160–162. |
| Words (orig → rev, Δ) | 14 → 29 (+15) ⚠ |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M13. Sect. 3.1

| Field | Content |
|---|---|
| Original Text | `\item K2: an active child is not N/A;` |
| Identified Problem | Brief 5.5: K2 is a completeness requirement of the study representation (refused/don't know answers exist in the survey and were excluded at cohort construction). |
| Revised Text | `\item K2 (completeness): an active child is not N/A;` |
| Rationale | Name K1 applicability, K3 allowed values; add one sentence: 'Refused or unknown answers were excluded when building the cohort, so K2 is a requirement of our representation.'  |
| Words (orig → rev, Δ) | 7 → 8 (+1) ⚠ |
| Type | Scientific clarification |
| Verification Status | VERIFICATION REQUIRED |

## M14. Sect. 3.2

| Field | Content |
|---|---|
| Original Text | `Any change in prediction after the reset therefore comes from the inconsistent part of the CF; the model is never retrained.` |
| Identified Problem | Brief 5.5: dependence is relative to this reset; no real-world causality. |
| Revised Text | `Any change in prediction after the reset therefore comes from the inconsistent part of the CF, as encoded by this reset; the model is never retrained, and the diagnostic says nothing about real-world causes.` |
| Rationale | Scoping only. |
| Words (orig → rev, Δ) | 21 → 34 (+13) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | READY FOR REVISION |

## M15. Sect. 3.2

| Field | Content |
|---|---|
| Original Text | `Two secondary checks follow the same idea. A \emph{fill check} replaces a missing active answer (a K2 break) by the value 0; it is not informative under the zero encoding, where N/A is already 0. A \emph{range check} moves an out-of-range answer (a K3 break) to the nearest allowed value.` |
| Identified Problem | Brief 5.5: move K2/K3 procedures to appendix; fill check is not a semantic repair. |
| Revised Text | `Two secondary checks for K2 and K3 breaks follow the same idea (Appendix~A).` |
| Rationale | Appendix A keeps the full procedure text plus "the fill value 0 is a diagnostic literal, not a valid answer". |
| Words (orig → rev, Δ) | 50 → 14 (-36) |
| Type | Editorial (appendix transfer) |
| Verification Status | READY FOR REVISION |

## M16. Sect. 3.3

| Field | Content |
|---|---|
| Original Text | `DiCE Random draws candidates uniformly within the training range in batches of 100 and stops once it has found four prediction-valid candidates.` |
| Identified Problem | Does not match dice-ml 0.12 (verification V-I1). |
| Revised Text | `DiCE Random draws one random value per feature for each of 100 rows, then, sweep by sweep, copies one more randomly chosen feature from these values into each row and scores all 100 rows; after at least two sweeps it stops once it has four distinct prediction-valid rows, and it returns four of them at random if it has more.` |
| Rationale | Code fact from dice-ml 0.12 _generate_counterfactuals. Author decision D3 on the last clause. |
| Words (orig → rev, Δ) | 22 → 60 (+38) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | AUTHOR DECISION REQUIRED |

## M17. Sect. 3.3

| Field | Content |
|---|---|
| Original Text | `The three generators thus see the same raw candidate stream until their stopping points differ (verified in tests).` |
| Identified Problem | Brief 5.5: identical streams do not imply identical numbers of processed candidates; model evaluations are not total cost. |
| Revised Text | `The three generators thus see the same raw candidate stream until their stopping points differ (verified in tests), so they may process different numbers of candidates. A model evaluation counts one scored row; rule checks and repairs are not counted, so evaluation counts are not total computational cost.` |
| Rationale | Ledger semantics verified (V-I4, V-I5, V-I18). |
| Words (orig → rev, Δ) | 18 → 48 (+30) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | READY FOR REVISION |

## M18. Algorithm 1

| Field | Content |
|---|---|
| Original Text | `\textbf{Output:} a semantically valid candidate.` |
| Identified Problem | Brief 5.5: output is not necessarily prediction-valid; make the loop explicit. |
| Revised Text | `\textbf{Output:} a candidate that passes K1--K3 (not necessarily prediction-valid).` |
| Rationale | Also rewrite step 2 as "for each follow-up feature c in dependency order do … end for" with steps 3–5 indented inside the loop; no change to logic (V-I6). |
| Words (orig → rev, Δ) | 5 → 9 (+4) ⚠ |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M19. Sect. 4 Protocol

| Field | Content |
|---|---|
| Original Text | `Three changes were logged after the tag, all before the affected results were seen: (1) a data-loader bug fix (the XPT reader returned exact zeros as values near $10^{-79}$, which were reset to 0); (2) a guard that stops a run if a generator keeps sending candidates long after the budget is spent ($>$100{,}000 rows), and a state identity at a precision of $10^{-4}$; (3) dropping the planned GeCo comparison.` |
| Identified Problem | Brief 5.6: move technical deviation details to appendix; timing wording for #1 (V-P3); GeCo reason is an author decision. |
| Revised Text | `Three changes were logged after the tag, all before any counterfactual was generated: a data-loader fix, a guard against generators that never stop after the budget is spent (Appendix~B), and dropping the planned GeCo comparison by author decision.` |
| Rationale | DEVIATIONS.md #1–#3; Appendix B keeps the full text. |
| Words (orig → rev, Δ) | 72 → 39 (-33) |
| Type | Editorial (appendix transfer) |
| Verification Status | READY FOR REVISION |

## M20. Sect. 4 Distance

| Field | Content |
|---|---|
| Original Text | `where $x_j$ is the value of feature $j$ (with N/A stored as 0) and $r_j$ is its range (maximum minus minimum) in the training data;` |
| Identified Problem | Brief 5.6: distance is computed in canonical space, independent of the model encoding. |
| Revised Text | `computed in the canonical feature space, independently of how the model encodes N/A, where $x_j$ is the value of feature $j$ (with N/A stored as 0) and $r_j$ is its range (maximum minus minimum) in the training data;` |
| Rationale | space.py verified. |
| Words (orig → rev, Δ) | 25 → 38 (+13) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | READY FOR REVISION |

## M21. Sect. 4 Outcomes

| Field | Content |
|---|---|
| Original Text | `Secondary contrasts use 95\% intervals.` |
| Identified Problem | Brief 5.6: thresholds are study-specific; SDR conditional on coverage. |
| Revised Text | `Secondary contrasts use 95\% intervals. The thresholds 0.10 and 0.05 are practical-relevance criteria chosen for this study, not general standards. SDR is conditional on a CF being found and is read together with coverage.` |
| Rationale | Protocol 00 §8.3 ("δ là ngưỡng mô tả, chọn trước"). |
| Words (orig → rev, Δ) | 5 → 34 (+29) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | READY FOR REVISION |

## M22. Sect. 5.1 heading

| Field | Content |
|---|---|
| Original Text | `\paragraph{Most primary CFs of DiCE Random are shortcuts, on both cycles.} In every cell, the primary CF returned by DiCE Random was a semantic shortcut for more than half of the queries.` |
| Identified Problem | Brief 5.7: distinguish point estimates above 50% from bounds above 50% (lower bounds are 0.457–0.707). |
| Revised Text | `\paragraph{Most primary CFs of DiCE Random are shortcuts, on both cycles.} In every cell, the estimated SDR of DiCE Random was above 0.5.` |
| Rationale | E-1, E-2. |
| Words (orig → rev, Δ) | 32 → 23 (-9) |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M23. Sect. 5.1

| Field | Content |
|---|---|
| Original Text | `The problem is not limited to median imputation: with zero encoding the rate is still 54--69\% on 2017--2018.` |
| Identified Problem | Brief 5.7: do not claim independence of all preprocessing. |
| Revised Text | `The shortcut appeared under all three tested encodings (zero: 54--69\% on 2017--2018).` |
| Rationale | E-5. |
| Words (orig → rev, Δ) | 18 → 12 (-6) |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M24. Sect. 5.1 heading

| Field | Content |
|---|---|
| Original Text | `\paragraph{The shortcut was not needed.}` |
| Identified Problem | Brief 5.7: absolute heading. |
| Revised Text | `\paragraph{Closer semantically valid alternatives were often available.}` |
| Rationale | Author-approved wording. |
| Words (orig → rev, Δ) | 5 → 7 (+2) ⚠ |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M25. Sect. 5.1

| Field | Content |
|---|---|
| Original Text | `Among queries whose primary CF was a shortcut, the generator's own log already contained a semantically valid CF that was strictly closer to the query (Eq.~\ref{eq:l1}) in 55--77\% of cases on 2017--2018 and 60--86\% on 2015--2016. The shortcut was thus usually not needed to obtain a closer explanation; we did not test why DiCE returned the shortcut CF instead.` |
| Identified Problem | "60–86%" should be 60–85% (V-M3); distinguish evaluated candidates from returned CFs. |
| Revised Text | `Among queries whose primary CF was a shortcut, the candidates the search had already evaluated included a prediction-valid, semantically valid candidate strictly closer to the query (Eq.~\ref{eq:l1}) in 55--77\% of cases on 2017--2018 and 60--85\% on 2015--2016. We did not test why it was not returned.` |
| Rationale | E-9, E-10, E-11. |
| Words (orig → rev, Δ) | 60 → 47 (-13) |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M26. Sect. 5.1 kNN

| Field | Content |
|---|---|
| Original Text | `\paragraph{A kNN plausibility check misses most shortcuts.} Among all returned CFs, the kNN distance ranks shortcut CFs as less typical (AUROC 0.63--0.94 on 2017--2018; 0.60--0.95 on 2015--2016). At the 95th-percentile threshold, however, it flags only 0--19\% of them on 2017--2018 and 0--12\% on 2015--2016. The codebook rules, by definition, identify every inconsistent CF.` |
| Identified Problem | Population is wrong (V-K1: primary CFs of DiCE Random and DiCE Genetic); AUROC vs threshold-specific rate; codebook detects violations, reset tests dependence. |
| Revised Text | `\paragraph{The tested kNN check misses most shortcuts.} Over the primary CFs of DiCE Random and DiCE Genetic, the kNN distance ranks shortcut CFs as less typical across thresholds (AUROC 0.63--0.94 on 2017--2018; 0.60--0.95 on 2015--2016), but at the frozen threshold (95th percentile of real test rows) it flags only 0--19\% and 0--12\% of them. Codebook rules find every rule violation; only the reset shows which violations the prediction depends on.` |
| Rationale | E-13; scripts/g3_analyze.py:116–137, 337–366. |
| Words (orig → rev, Δ) | 53 → 70 (+17) ⚠ |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M27. Sect. 5.2

| Field | Content |
|---|---|
| Original Text | `Filtering gives a similar gain, at a small loss of coverage.` |
| Identified Problem | Unquantified; the SVC gap to Filtering is a coverage gap (E-23). |
| Revised Text | `Filtering gives a similar gain but finds no CF for some queries (coverage 0.93--0.98 on 2017--2018 and 0.95--1.00 on 2015--2016; Table~\ref{tab:coverage}).` |
| Rationale | Table 4 values. |
| Words (orig → rev, Δ) | 11 → 22 (+11) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | READY FOR REVISION |

## M28. Sect. 5.2

| Field | Content |
|---|---|
| Original Text | `filtering needed fewer model evaluations per query (SK-DiCE $-$ filtering $+$146 [144, 148] on both cycles; roughly 3.3--3.5 times fewer)` |
| Identified Problem | Ratio range imprecise (V-R5). |
| Revised Text | `filtering needed fewer model evaluations per query (SK-DiCE $-$ filtering $+$146 [144, 148] on both cycles; SK-DiCE used about 3.3 (2017--2018) and 3.4 (2015--2016) times as many)` |
| Rationale | E-26. |
| Words (orig → rev, Δ) | 20 → 27 (+7) ⚠ |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M29. Sect. 5.3

| Field | Content |
|---|---|
| Original Text | `DiCE's post-hoc sparsity step neither added nor removed shortcuts (all differences within $\pm0.004$ and equivalent).` |
| Identified Problem | Individual-level claim from aggregate evidence (V-S3). |
| Revised Text | `DiCE's post-hoc sparsity step did not change the SDR or SVC in aggregate (all differences within $\pm0.004$ and equivalent).` |
| Rationale | E-34. |
| Words (orig → rev, Δ) | 15 → 19 (+4) ⚠ |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M30. Sect. 5.3

| Field | Content |
|---|---|
| Original Text | `and no CF lost validity under the range check.` |
| Identified Problem | Tiny n (V-S2). |
| Revised Text | `and none of the few CFs with an out-of-range answer (at most 5 per cell) lost validity under the range check.` |
| Rationale | E-37. |
| Words (orig → rev, Δ) | 9 → 21 (+12) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | READY FOR REVISION |

## M31. Sect. 5.3

| Field | Content |
|---|---|
| Original Text | `with $k=1$, two NaN cells reached partial detection on both cycles, and no setting reached full detection.` |
| Identified Problem | Use frozen labels (E-14). |
| Revised Text | `with $k=1$, two NaN cells were classified as partial on both cycles, and no setting met the frozen ``detects'' criterion.` |
| Rationale | protocol 00 §7.3. |
| Words (orig → rev, Δ) | 17 → 20 (+3) ⚠ |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M32. Sect. 5.3

| Field | Content |
|---|---|
| Original Text | `E2 stayed better in all cells when we excluded pregnant participants, kept diastolic readings of zero, or used observed instead of codebook ranges for K3.` |
| Identified Problem | K3 observed-range evidence file is empty and the check had no discriminating power (V-S7). |
| Revised Text | `E2 stayed better in all cells when we excluded pregnant participants or kept diastolic readings of zero. Using observed instead of codebook ranges for K3 changed nothing, because DiCE samples only within the training range.` |
| Rationale | E-32, E-33; G5 report line 124. Regenerating sens_k3obs_E2.csv needs approval (D4). |
| Words (orig → rev, Δ) | 25 → 35 (+10) ⚠ |
| Type | Scientific clarification |
| Verification Status | AUTHOR DECISION REQUIRED |

## M33. Discussion

| Field | Content |
|---|---|
| Original Text | `The reset in Eq.~\ref{eq:shortcut} asks whether validity \emph{depends} on the violation, and it is cheap whenever the data come with a codebook; the kNN check we tested did not replace it. Once the structure is known, the fix is simple; the harder step is to recognise that the structure must be encoded at all.` |
| Identified Problem | Brief 5.10: remove unsupported "cheap"; add interaction of semantics × encoding × classifier × search; dependency-aware preprocessing; repair does not consistently beat filtering. |
| Revised Text | `The reset in Eq.~\ref{eq:shortcut} asks whether validity \emph{depends} on the violation; the kNN check we tested did not replace it. The shortcut arises from the interaction of survey semantics, the N/A encoding, the classifier and the search. Filtering and repair both prevented the defined violations, and repair did not consistently outperform filtering. A dependency-aware preprocessing step that resets inapplicable answers before every model evaluation would also prevent the K1 shortcut we define, but consistent model inputs do not by themselves make the returned explanation consistent; we did not benchmark this option.` |
| Rationale | All statements traceable; no new empirical claim. |
| Words (orig → rev, Δ) | 55 → 92 (+37) ⚠ |
| Type | Scientific clarification (increases words) |
| Verification Status | READY FOR REVISION |

## M34. Conclusion

| Field | Content |
|---|---|
| Original Text | `For a survey-based hypertension model, the primary CF of DiCE Random often reached the desired prediction only through a survey record that the questionnaire could not produce. This held in every tested setting on two survey cycles, and the kNN check we used missed most cases. Codebook knowledge removed the problem; in the tested settings, filtering was enough and needed fewer model evaluations than repair.` |
| Identified Problem | Brief 5.12: answer both RQs; remove "only through", "filtering was enough". |
| Revised Text | `RQ1: for a survey-based high blood pressure model, the primary CF of DiCE Random lost its desired prediction after the applicability reset for 51.7--77.7\% of queries in every tested setting on two survey cycles, and the kNN check we tested missed most of these CFs. RQ2: adding the codebook rules to a matched search removed the shortcut; repair reached full coverage, while filtering used about a third of the model evaluations and gave closer CFs.` |
| Rationale | E-1, E-2, E-13, E-20–E-27. |
| Words (orig → rev, Δ) | 65 → 75 (+10) ⚠ |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |

## M35. Data and Code Availability

| Field | Content |
|---|---|
| Original Text | `The source code is under continued development to support related research and will be made publicly available upon completion of this development.` |
| Identified Problem | The GitHub repository is currently public (V-D1); statement inaccurate and anonymity at risk. |
| Revised Text | [author decision D1: make the repository private during review and keep the sentence, or cite an anonymised archive] |
| Rationale | Brief 5.13. |
| Words (orig → rev, Δ) | 22 → 0 (-22) |
| Type | Unresolved |
| Verification Status | BLOCKED |

## M36. Intro ¶1

| Field | Content |
|---|---|
| Original Text | `In health screening, they read like advice (``if you were more active, the model would not flag you''), so they should describe a record that the data source could contain.` |
| Identified Problem | Brief 5.3: avoid claims about clinical advice; also shortens. |
| Revised Text | `In health data, a CF should at least describe a record that the data source could contain.` |
| Rationale | Removes the advice framing; no evidence needed. |
| Words (orig → rev, Δ) | 30 → 17 (-13) |
| Type | Editorial |
| Verification Status | READY FOR REVISION |

## M37. Sect. 5.3 (whole paragraph)

| Field | Content |
|---|---|
| Original Text | `\emph{Secondary diagnostics.} CFs whose only break was a K2 break were too few for a conclusion (fewer than 30 in most cells on 2017--2018 and in all cells on 2015--2016), and no CF lost validity under the range check. DiCE's post-hoc sparsity step neither added nor removed shortcuts (all differences within $\pm0.004$ and equivalent). A version of DiCE Genetic with its known mutation bug fixed gave similar SDRs (1.5--5.6\%). For the kNN check, sensitivity runs used other $k$, a Euclidean distance and a different NaN penalty; with $k=1$, two NaN cells reached partial detection on both cycles, and no setting reached full detection.` |
| Identified Problem | Brief 7: move detailed secondary diagnostics to appendix, keep a concise summary. Supersedes M29–M31 if the appendix transfer is approved (their corrected wording moves to Appendix C). |
| Revised Text | `\emph{Secondary diagnostics} (Appendix~C). K2-only and out-of-range CFs were too few for a conclusion; post-hoc sparsity did not change SDR or SVC in aggregate; DiCE Genetic with its mutation bug fixed gave similar SDRs (1.5--5.6\%); and no tested kNN variant met the frozen ``detects'' criterion.` |
| Rationale | E-34–E-37, E-14; numbers unchanged. |
| Words (orig → rev, Δ) | 103 → 45 (-58) |
| Type | Editorial (appendix transfer) |
| Verification Status | AUTHOR DECISION REQUIRED |

## M38. Sect. 5.2

| Field | Content |
|---|---|
| Original Text | `A likely reason for the distance gap is that the repair draws an activated answer uniformly from its allowed values. The candidate distributions on 2017--2018 are consistent with this (median vigorous-work minutes 235 for SK-DiCE vs.\ 150 for filtering), but we did not test this explanation directly.` |
| Identified Problem | Brief 5.8: uniform sampling is a possible contributor, not an established cause; can be shorter. |
| Revised Text | `Uniform sampling of activated answers in the repair may contribute to the distance gap (median vigorous-work minutes 235 for SK-DiCE vs.\ 150 for filtering on 2017--2018); we did not test this directly.` |
| Rationale | E-28. |
| Words (orig → rev, Δ) | 47 → 32 (-15) |
| Type | Scientific clarification |
| Verification Status | READY FOR REVISION |
