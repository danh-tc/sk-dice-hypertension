# Author decisions needed before Phase 2 (manuscript revision)

Only genuinely open items are listed. Each has a recommendation. Evidence references point to `verification_report.md` (V-/E- IDs) and `revision_matrix.md` (M-rows).

## D1. Repository visibility and Data and Code Availability (blocking)

- **Finding:** `danh-tc/sk-dice-hypertension` is **public** on GitHub (API `private: false`). It contains the manuscript, protocol, results and the author's GitHub handle. The default branch is `claude/project-thread-neopry`.
- **Why it matters:** RAIDS requires anonymised submissions; a reviewer searching for the title or "SK-DiCE" may find the repository. The current statement "will be made publicly available upon completion" is inaccurate while the code is already public.
- **Options:** (a) make the repository private until after review and keep the current statement; (b) keep it public, cite an anonymised archive (e.g. an anonymous mirror) and change the statement; (c) keep both as they are (not recommended).
- **Recommendation:** (a). This is a change in GitHub settings that only the owner can make (Settings → General → Danger Zone → Change visibility; also change the default branch to `main`).

## D2. Declarations

- **AI use:** the current Acknowledgments name Claude only (your verbatim text). The brief asks that Claude, ChatGPT and any other tools whose contributions are in the manuscript be listed. An earlier version named ChatGPT. RAIDS: LLM use must be documented; pure copy editing need not be. **Decision:** which tools to list and for what. Recommendation: list every tool whose output entered the text or code, with its role.
- **Competing interests:** "no competing interests" is unchanged since v1.0. **Decision:** confirm for all authors.

## D3. DiCE Random's stopping and sub-sampling behaviour (M16)

- **Finding (code fact, dice-ml 0.12):** DiCE Random changes one more random feature per row per sweep, stops after at least two sweeps once it has four valid rows, and **returns a random 4** of all valid rows found. The primary CF is the closest of those 4.
- **Why it matters:** the paper's description of the sampler is inaccurate (V-I1), and this fact bears directly on the result that closer valid alternatives were often available. The brief says "do not infer why a closer alternative was not returned".
- **Options:** (a) describe the sampler accurately, including the random sub-sampling, as a property of the generator, without claiming it explains the result; (b) describe only sweeps and stopping, omit sub-sampling; (c) keep the current sentence.
- **Recommendation:** (a). It is a verifiable implementation detail, not an inference; omitting it would leave readers with an incomplete method.

## D4. K3 observed-range sensitivity (M32)

- **Finding:** `reports/g5/sens_k3obs_E2.csv` is empty (0 rows). The G5 report says results were identical to the main run because DiCE samples only within the training range, so the check cannot change anything (V-S7).
- **Options:** (a) report it as non-informative (proposed text in M32); (b) drop it from the paper; (c) approve re-running `scripts/g5_analyze.py` to regenerate the CSV (no new CFs, analysis only) before keeping the claim "E2 stayed better".
- **Recommendation:** (a), and optionally (c) for the audit trail. Re-running needs your approval under the brief (§3.2).

## D5. Appendix (M15, M19, M37; page_budget §4.3)

- **Question:** use an appendix for secondary diagnostics, deviation details and sensitivity details?
- **Trade-off:** RAIDS excludes appendices from the page count, which gives room for required clarifications; reviewers may skip it. Without an appendix, the main text reaches about 10.9 pages after the required clarifications, or about 10.5 with optional cuts O1–O5.
- **Recommendation:** short appendix (A–C, about 0.85 page), with one-sentence summaries kept in Sect. 5.3.

## D6. Wording that changes scientific emphasis

Please confirm each (all are consistent with the evidence):

1. RQ2 back to the frozen wording "mitigate" (M06). The current "remove" differs from the protocol.
2. "loses the desired class when the violation is reset" instead of "only because of that violation" (M04, M02).
3. kNN results described over **primary CFs of DiCE Random and DiCE Genetic** (M26). Your brief says "all returned CFs"; the code and protocol say primary CFs.
4. "60–85%" instead of "60–86%" on 2015–2016 (M25).
5. "SK-DiCE used about 3.3 (2017–2018) and 3.4 (2015–2016) times as many model evaluations" instead of "roughly 3.3–3.5 times fewer" (M28).
6. Describe the SK-DiCE − Filtering SVC difference as a coverage difference (Filtering finds no CF for some queries) (M27).
7. E1 described as the SDR of DiCE Random, with a note that the frozen E1 also covers DiCE Genetic (V-P5).
8. Dependency-aware preprocessing mentioned as an unbenchmarked alternative in the Discussion (M33).

## D7. Literature additions

- **Finding:** two adjacent works are not cited: Kanamori et al., *Algorithmic Recourse with Missing Values* (arXiv 2304.14606, preprint), and Ashrah et al., *SAFER* (XAI-KG@ISWC 2026, CEUR Vol-4318). Asael et al. re-check the label after projection, which the Related Work should state (M08).
- **Options:** (a) add both in one sentence each; (b) add SAFER only (peer-reviewed workshop, closest in spirit); (c) add none and only fix the Asael description.
- **Recommendation:** (b) plus the Asael fix. The brief limits literature expansion; Kanamori is a preprint about ordinary missingness.

## D8. Novelty statement

- **Finding:** no direct overlap found in a targeted (not systematic) search; Scopus, ACM DL and IEEE Xplore were not searched.
- **Recommendation:** keep "we measure" and "we quantify" wording; no "first". If a stronger claim is wanted, a systematic search on those databases is needed first (outside this phase).

## D9. Items outside the approved scope (for information only; not proposed)

- No new experiments are proposed.
- Optional analysis-only re-run for D4 (needs approval).
- Reporting the 2015–2016 median switched-on values (E-12) or the two J DiCE Genetic XGB K2-only SDR estimates (V-S1) would add existing results that the paper currently omits; recommended only in the appendix if D5 is approved.
