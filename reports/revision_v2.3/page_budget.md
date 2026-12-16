# Page budget: v2.2 baseline and v2.3 proposal

## 1. Baseline (v2.2, `73be415`, compiled 2026-12-15)

| Item | Value |
|---|---|
| Total pages | 13 |
| Main content | p.1 to about two thirds of p.11, ≈ **10.6 pages** (Abstract to Data and Code Availability) |
| Excluded from RAIDS count | Acknowledgments, Disclosure of Interests (top of p.12), References (p.12–13) |
| Official limit | short paper 6–11 pages, excluding appendices, references and acknowledgements (RAIDS 2027 CFP); "each page over the limit costs an extra charge" |
| Overflow | **none**; headroom ≈ 0.4 page (≈ 170 words of running text) |
| Brief's target | rigorous conference paper within the limit; no aggressive font, margin or spacing changes |

## 2. Words by section (running text, floats excluded)

Counted from `main.tex` with LaTeX commands removed; each citation, reference and inline math group counts as one word.

| Section | Words |
|---|---|
| Abstract | 218 (230 incl. keywords) |
| 1 Introduction (incl. RQs, contributions) | 394 |
| 2 Related Work | 249 |
| 3.1 Survey Rules and Semantic Validity | 188 |
| 3.2 Semantic Shortcut Diagnosis | 325 |
| 3.3 Knowledge-Guided Mitigation | 150 |
| 4 Experimental Setup | 592 |
| 5.1 RQ1 | 366 |
| 5.2 RQ2 | 305 |
| 5.3 Robustness | 215 |
| 6 Discussion and Limitations | 267 |
| 7 Conclusion | 90 |
| Data and Code Availability | 38 |
| **Total running text** | **≈ 3,400** |

Full text pages hold about 420–500 words (p.10: 502).

## 3. Figure, table and algorithm footprint (measured on the rendered pages)

| Float | Page | Share of page |
|---|---|---|
| Fig. 1 diagnostic | 2 | ≈ 0.35 |
| Table 1 survey rules | 4 | ≈ 0.25 |
| Fig. 2 workflow | 5 | ≈ 0.40 |
| Algorithm 1 | 6 | ≈ 0.45 |
| Table 2 configuration | 7 | ≈ 0.55 |
| Table 3 primary endpoints | 8 | ≈ 0.60 |
| Fig. 3 forest plot | 9 | ≈ 0.40 |
| Table 4 coverage/SVC | 9 | ≈ 0.25 |
| **Total** | | **≈ 3.25 pages** |

All floats are required in the main paper by the brief (§7), so savings must come from running text.

## 4. Estimated changes

### 4.1 Edits in `revision_matrix.md`

| Group | Rows | Δ words |
|---|---|---|
| Required clarifications that add words (abstract, reset scoping, sampler description, evaluation ≠ cost, canonical distance, thresholds, filtering coverage, discussion) | M02, M05, M14, M16, M17, M20, M21, M27, M30, M33 | ≈ +250 |
| Related Work restructure (synthesis added, gap sentences removed) | M08–M11 | ≈ +30 |
| Appendix transfers in text (K2/K3 checks, deviation details, secondary diagnostics) | M15, M19, M37 | ≈ −127 |
| Wording fixes and trims | others | ≈ −10 |
| **Net (M01–M38; M29–M31 superseded if M37 is approved)** | | **≈ +130 to +150** |

Running text ≈ 3,400 → ≈ 3,540 words: about **+0.3 page**, so the main content would reach **≈ 10.9 pages**, still within 11 but with little margin.

### 4.2 Optional reductions not yet in the matrix (to restore margin)

| ID | Where | Change | Est. Δ words | Risk |
|---|---|---|---|---|
| O1 | Sect. 3.2 reset validation | rewrite as purpose → procedure → result in three sentences (brief 5.5) | −30 | low |
| O2 | Sect. 4 Outcome measures | drop the re-definition of SDR (Eq. 2 already defines it) and merge the coverage/SVC definitions with Table 4 caption | −35 | low |
| O3 | Intro ¶3 + Contributions | remove repetition of the violation/dependence distinction already in the abstract and Fig. 1 caption | −40 | low |
| O4 | Discussion first paragraph vs Conclusion | keep the implication once | −40 | low |
| O5 | Limitations (four groups) | regroup 13 items into four bullets (brief 5.11); merge "GeCo" with "generalisability" | −20 to +20 | medium: must not drop any listed limitation |
| **Total O1–O5** | | | **≈ −150** | |

With O1–O5 the main content returns to **≈ 10.5–10.6 pages**.

### 4.3 Proposed appendix (placed before the references, headed "Appendix", referred to in the text; Springer guideline)

| Part | Content moved | Source rows | Approx. size |
|---|---|---|---|
| A. Secondary diagnostics | fill check (K2) and range check (K3) procedures and counts; ON-only n per cell; DOM-inconsistent n per cell | M15, M37 | 0.3 page |
| B. Protocol deviations and technical details | XPT zero fix (10^-79), stall guard (> 100,000 rows), state identity 10^-4, KD-tree setup rows | M19 | 0.25 page |
| C. Sensitivity details | post-hoc sparsity, patched Genetic, kNN variants (k, Euclidean, NaN penalty) with frozen labels, cohort sensitivities with ranges (0.583–0.802; 0.625–0.809), K3 observed-range note | M37 | 0.3 page |
| (optional) D. Ablation and budget table | per-cell K1-only, K1+K2, B = 100/400 | brief §7 | 0.3 page |

Appendix pages are excluded from the RAIDS count, but reviewers may not read them. Nothing unfavourable to SK-DiCE is moved: the filtering-versus-repair trade-off, the non-replicated SVC advantage and the cost and proximity results stay in Sect. 5.2.

## 5. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Clarifications grow during drafting | main text exceeds 11 pages (extra charge, reviewer concern) | track word count per section against §4; apply O1–O5 first |
| Appendix used as overflow | readers miss secondary evidence | keep one-sentence summaries in Sect. 5.3 with numbers |
| Abstract near 250 words (draft ≈ 240) | limit breach | recount after final wording |
| Float placement changes | blank space (v2.2 already has an underfull float page 7) | check every page after compile; no spacing hacks |
| Related Work synthesis adds words | +60 | offset by removing four gap sentences (already in M08–M11) |
