# Final Page Budget — v2.3

Measured on the compiled PDF `paper/latex/main.pdf` (branch `revision/v2.3`), Springer LNCS class, template fonts, margins and spacing unchanged (no `\vspace`, font-size or geometry hacks were added).

## Pages

| Item | v2.2 (73be415) | v2.3 |
|---|---|---|
| Total PDF pages | 13 | 14 |
| Last page of main content (title → Conclusion) | 11 | 11 |
| Counted main-content pages | ≈11 (Conclusion ends p11) | **11** (Conclusion ends near the bottom of p11) |
| Data and Code Availability | p11 | p11 (bottom) |
| Acknowledgments + Disclosure of Interests | p11–12 | p12 |
| Appendix (A–C) | — | p12–13 |
| References | p12–13 | p13–14 |

RAIDS 2027 short papers: 6–11 pages excluding appendices, references, acknowledgements and similar sections. Counted main content = 11 pages → **within the limit**, at its upper end (target 10.5–11 met). The Data and Code Availability paragraph sits on p11 below the Conclusion; even if a reviewer counted it, the main content would still end on p11.

## Floats retained in the main text (D5)

3 figures (Fig. 1 diagnostic, Fig. 2 workflow, Fig. 3 forest plot), 4 tables (Tables 1–4), 3 numbered equations (Eqs. 1–3), Algorithm 1. No float was moved to the appendix.

## Abstract

243 words (LaTeX commands stripped, `\emph{}` content counted; numeric ranges counted as one word). Springer limit 150–250 → PASS.

## Words by section (LaTeX source, commands/citations stripped, floats excluded; approximate)

| Section | v2.2 | v2.3 | Δ |
|---|---|---|---|
| Front matter + abstract + keywords | 259 | 283 | +24 |
| 1 Introduction | 390 | 384 | −6 |
| 2 Related Work | 241 | 264 | +23 |
| 3.1 Survey Rules and Semantic Validity | 184 | 190 | +6 |
| 3.2 Semantic Shortcut Diagnosis | 326 | 301 | −25 |
| 3.3 Knowledge-Guided Mitigation | 146 | 198 | +52 |
| 4 Experimental Setup | 599 | 544 | −55 |
| 5.1 RQ1 | 371 | 375 | +4 |
| 5.2 RQ2 | 310 | 320 | +10 |
| 5.3 Robustness Analysis | 219 | 129 | −90 |
| 6 Discussion and Limitations | 265 | 260 | −5 |
| 7 Conclusion + declarations | 192 | 223 | +31 |
| Appendix A–C | 0 | 546 | +546 |
| **Main text total (excl. appendix)** | **3502** | **3471** | **−31** |

Net effect: the main text stayed the same length while gaining the accurate sampler description (D3, +52 in 3.3), SAFER/Kanamori (D7), the exact budget accounting (M32) and named AI tools (D2). This was paid for by moving K2/K3 diagnostics, deviations, software versions and sensitivity details to the appendix (D5), removing the K3 observed-range claim (D4), and condensing the Robustness section (O1–O5).

## Formatting checks

- LaTeX warnings: 0; overfull hboxes: 0; remaining underfull boxes only in bibliography URLs (cosmetic).
- All fonts embedded (pdffonts: no non-embedded font).
- PDF metadata: no author field; Creator "TeX".

## v2.3.1 (Phase 3)

Total 14 pages; counted main content 11 pages (Conclusion ends on p11; Data and Code Availability at the bottom of p11; Acknowledgments, Disclosure and Appendix p12–13; References p13–14). Abstract unchanged (243 words). F01–F06 added ≈+55 words; offset by ≈−30 words of wording trims plus the shorter F01 sentence. No layout changes.
