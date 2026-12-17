# CURRENT RESEARCH PROJECT CONTEXT

Repository: https://github.com/danh-tc/sk-dice-hypertension

Target conference: AMI 2027 — KEIS workshop.

Template: Springer LNCS/CCIS v2.25.

Paper type: Full research paper.

Working page limit: 12–15 pages, including references and appendices. Reconfirm against the official conference requirements before submission.

Preferred final length: 13–14 pages.

Abstract limit: 250 words.

Author's preferred abstract limit: 245 words.

Active branch: claude/project-thread-r6z44p

Active pull request: https://github.com/danh-tc/sk-dice-hypertension/pull/1

Latest reviewed commit:
46045a496faed61a9e7322529e2bafa7919558b6

Main manuscript:
paper/latex/main.tex

Compiled manuscript:
paper/latex/main.pdf

## FROZEN TITLE

When Counterfactuals Rely on Structural Missingness: Semantic Shortcuts in Health Survey Data

## RESEARCH POSITIONING

The primary contribution is diagnostic and empirical, not a new optimization algorithm.

The paper investigates whether prediction-valid counterfactual explanations depend on inconsistent values assigned to structurally inapplicable survey features.

The main contributions include:

- Semantic shortcut definition.
- Reset-based diagnostic.
- Shortcut Dependence Rate (SDR).
- Empirical analysis across classifiers, encodings and independent NHANES cycles.
- Evaluation of nearest-neighbour plausibility checks.
- Knowledge-guided mitigation using rule-based repair and filtering.

SK-DiCE is a secondary methodological contribution.

Do not position SK-DiCE as a universally superior counterfactual generator.

## FROZEN RESEARCH QUESTIONS

RQ1 (main): How common are semantic shortcuts in counterfactual explanations generated from survey data with structural missingness?

RQ2 (secondary): How effectively can survey rules reduce semantic shortcuts in counterfactual generation under comparable search budgets?

## REVIEW STATUS

- Title: FROZEN.
- Abstract and Keywords: FROZEN.
- Final abstract word count: 244 words, independently verified.
- Introduction: FROZEN.
- Final Introduction prose word count: 307 words, independently verified.
- Introduction and Figure 1 frozen at commit `8e76ab5e07f47a1393517edb85d36b54b26cd6d9`.
- Related Work: FROZEN.
- Final Related Work prose word count: 261 words, independently verified.
- Related Work frozen at commit `8fa57b99f9f3f5f3454a56c9c3eb685fe76925ef`.
- Methodology: FROZEN at source level.
- Section 3.1 — Survey Rules and Semantic Validity: FROZEN at commit 5264d4f17079289d52d622a984ecb2658597b150.
- Section 3.2 — Semantic Shortcut Diagnosis: FROZEN at commit ac518fc489484195ef829dcb2991528912e3152c.
- Section 3.3 — Knowledge-Guided Mitigation: FROZEN at commit 46045a496faed61a9e7322529e2bafa7919558b6.
- Three-generator matched-stream test source independently verified in tests/test_sk_dice.py::test_same_raw_stream_as_matched_baselines, lines 66–76.
- New test execution: NOT RUN because dice-ml is unavailable in the implementation environment.
- Experimental Setup: NEXT.
- Results: Pending AMI review.
- Discussion and Limitations: Pending AMI review.
- Conclusion: Pending AMI review.
- Appendices and References: Pending AMI review.
- Final Springer and AMI compliance audit: Pending.

The official template and source-level formatting have already been reviewed.

Final PDF rendering, metadata, compilation logs and complete submission compliance still require verification.

The manuscript is reported to contain 14 pages, with zero compilation errors, zero warnings and zero overfull boxes. Figure 2 label overlap and the previously reported whitespace near Table 2 have been resolved according to the implementation report. Independent final PDF rendering and metadata verification remain pending.

Preserve the existing orivec document class option. It has already been approved.

## NEXT ACTION

Retrieve the latest repository state.

Confirm the current branch and commit.

Begin the independent review of Section 4 — Experimental Setup.

Follow the RESEARCH PAPER REVIEW GUIDELINE.

Preserve all frozen manuscript content.

Review one component at a time and explain tables, figures and experimental settings before proposing wording changes.

Render mathematical expressions directly in the review and explain their variables.

Maintain English B2 readability, scientific accuracy and the preferred 13–14-page manuscript length.

Deferred checks: Table 1 accessibility description, final rendered PDF and metadata audit, and runtime verification of the matched-stream test in an environment containing the pinned dependencies.

Do not proceed to implementation without author approval.
