# Submission plan: AMI 2027, KEIS workshop

Paper title: *When Counterfactuals Rely on Structural Missingness: Semantic Shortcuts in Health Survey Data*
(running title "Semantic Shortcuts in Health Survey Data").

Primary target: KEIS 2027 (Knowledge-Driven and Explainable Intelligent Systems) at AMI 2027, Springer CCIS
proceedings. Previous target: RAIDS 2027 short paper (LNICST). The scientific protocol
(`protocol/00_FROZEN_PROTOCOL.md`) and all results are unchanged by the venue switch.

## Requirements (checked on ami-conf.org/2027 on 2026-12-17)

| Item | Requirement |
|---|---|
| Paper | Full research paper, 12–15 pages including references and appendices |
| Format | Springer LNCS/CCIS single-column template, English, PDF |
| Review | Double-blind, at least 3 reviewers; non-compliant formatting or anonymity can be desk-rejected |
| Originality | Not published and not under review elsewhere (withdraw from RAIDS first if submitted there) |
| Round 2 deadline | 2026-12-24 23:59 AoE ("extended, final") = 2026-12-25 18:59 Vietnam time |
| Notification | 2027-01-10 |
| Camera-ready, registration, payment | 2027-01-20 |
| Conference | 2027-04-22 to 04-24, Vinh Long, in-person presentation |
| Portal | Microsoft CMT, as linked from the site; select the KEIS track |

## Springer LNCS/CCIS compliance (`paper/latex/`)

Sources: Springer's Instructions for Authors (PDF, repo root on the template branch) and the LNCS kit
v2.25 (2026-09-03), checked byte-for-byte against the official LaTeX2e Proceedings Template ZIP on 2026-12-17.

| Item | Rule | Status |
|---|---|---|
| Class | Official `llncs.cls` v2.25, `[runningheads]`, no changes to margins or spacing | done (was v2.20) |
| Fonts | Times, as in samplepaper v2.25: `newtxtext` + `newtxmath`, T1 encoding | done (was Latin Modern) |
| Bibliography | `splncs04` (shipped in the kit; the Instructions also name MathPhySci), numbered citations in square brackets in numerical order, DOIs where available | done |
| Headings | First two levels numbered | done |
| Tables | Editable LaTeX, caption above; a caption that is not a full sentence has no period | done |
| Figures | Caption below; vector; lettering ≥ 6 pt; legible in black and white | done (line styles + Okabe–Ito) |
| Colour | None in text, tables or equations | done |
| Abstract | 150–250 words, no footnotes | done (236 words) |
| Back matter | `credits` environment: Acknowledgments (AI use) and `\discintname` | done (was `\subsubsection*`) |
| Alt text | One description per figure, via `\Description` in each figure (template v2.25 writes `DescriptionTexts.txt`) | done; source text in `paper/latex/alt_text.md` |
| Length | 12–15 pages including references and appendices | 13 pages |
| Anonymity | Anonymous author block; PDF metadata empty (`hyperref` options); no repository link | done; check with `pdfinfo` |
| Camera-ready (if accepted) | LaTeX sources, `.bib`/`.bbl`, figures, PDF, author names, ORCIDs, licence to publish; authorship fixed after hand-over | later |

## Open items for the authors

- Acknowledgments text is still marked PROVISIONAL (G8 F06) in `main.tex`.
- Track: KEIS is the closest fit (knowledge-guided, explainable AI). The LDTG paper (`ldtg-hypertension`) was
  withdrawn from AMI (decided 2026-12-17), so this is the authors' only AMI 2027 submission.
- `algorithm` is a float defined with the `float` package. The Instructions ask LaTeX users to avoid
  self-defined environments; typesetters may convert it. Kept, because changing it would change the layout.
