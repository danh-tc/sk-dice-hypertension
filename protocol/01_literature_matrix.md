# Literature verification và comparison matrix — v1.0-rc2

(Không đổi nội dung so với rc1; review rc1 chấp nhận phần literature.)

Ngày tra cứu: 2026-12-15 (kế thừa audit sơ bộ `clinical-cf-semantics/reports/07_literature_audit.md`, 2026-12-12).
Nguồn đã mở trực tiếp: arXiv abstract/PDF, PVLDB PDF, trang chapter Springer, mã nguồn GeCo.jl. **Chưa** tra cứu có hệ thống trên Scopus/ACM DL/IEEE Xplore, nên không dùng "first" / "chưa ai nghiên cứu".

## 1. Xác minh ba tài liệu được yêu cầu

### 1.1 GeCo — Schleich et al. (ref [2] trong proposal)

| Trường | Proposal ghi | Đã xác minh |
|---|---|---|
| Tác giả | Schleich, M., et al. | **Maximilian Schleich, Zixuan Geng, Yihong Zhang, Dan Suciu** |
| Tiêu đề | GeCo: Quality Counterfactual Explanations in Real Time | Đúng |
| Venue | PVLDB 14(9), 1681–1693, 2021 | Đúng. DOI **10.14778/3461535.3461555** (thêm vào reference) |
| URL | vldb.org/pvldb/vol14/p1681-schleich.pdf | Đúng; arXiv 2101.01292 |

**Nội dung liên quan (đọc từ PDF và source):**
- Ngôn ngữ ràng buộc **PLAF**: rule IF/THEN trên `x` và `x_cf`; `@GROUP` buộc các feature tương quan chỉ nhận **tổ hợp giá trị đã xuất hiện trong dữ liệu** (active domain).
- Search: genetic algorithm tuỳ biến; population là candidate kèm tập group đã đổi; lấy mẫu theo tần suất trong dữ liệu; precompute feasible space theo group; cascading cho rule liên group.
- Model là black-box score; partial evaluation tăng tốc cho tree model và MLP.
- **Không** bàn về missing values, structural N/A hay skip pattern. **Không** đo validity có phụ thuộc vào vi phạm hay không.
- **Mã nguồn:** `github.com/mjschleich/GeCo.jl`, Julia, Apache-2.0, commit cuối `7b8c430` (2021-04-02), không có release. `score()` hỗ trợ `MLJ.Machine`, sklearn/torch qua `PyCall`, và **một `Function` bất kỳ** (`score(classifier::Function, df, _) = classifier(df)`), nên có thể bọc model XGBoost + encoder Python. Manifest được pin từ 2021 → rủi ro tương thích Julia hiện hành (xử lý ở G2a).

### 1.2 Asael et al. (ref [3])

| Trường | Proposal ghi | Đã xác minh |
|---|---|---|
| Tác giả | Asael, A., et al. | **Avia Asael, Nave Frost, Amir Gilad, Daniel Deutch** (thứ tự theo arXiv 2608.26335) |
| Tiêu đề | Realistic Counterfactual Explanations via Denial Constraints | Đúng |
| Venue | KDD 2026 | **KDD '26, pp. 33–44, DOI 10.1145/3770855.3817712** (DOI hiện trên trang arXiv; trang pp. lấy từ audit 2026-12-12) |
| arXiv | 2608.26335 | Đúng (nộp 2026-08-26). Code: Zenodo DOI 10.5281/zenodo.20271397 |

**Nội dung liên quan:**
- Denial constraints (DC) được **mine** bằng FastADC, cộng một số unary DC viết tay; giả định dữ liệu thoả DC.
- Method: **perturb-and-project** — DiCE sinh candidate bỏ qua DC, Z3 chiếu về tuple gần nhất thoả DC; projection bị đảo nhãn thì đưa lại vào hàng đợi; chọn k = 5 theo distance + diversity.
- Kết quả: CF của DiCE vi phạm DC ở 55.9–100% (theo audit cũ); CEM, CCHVAE, CRUDS, FeatureTweak vi phạm cao.
- **Không** báo tỉ lệ projection bị mất validity (đảo nhãn) — tức không định lượng shortcut dependence; **không** xét missing/N/A/skip pattern; **không** xét encoding; dataset: Adult, NY Housing, Tax, Census.
- → Đối thủ trực tiếp cho claim "DiCE vi phạm constraint + knowledge sửa được". Không phải đối thủ cho RQ1 (dependence).

### 1.3 Leofante et al. (ref [6])

| Trường | Proposal ghi | Đã xác minh |
|---|---|---|
| Tác giả | Leofante, F., Neider, D., & Yalçıner, M. | Đúng: **Francesco Leofante, Daniel Neider, Mustafa Yalçıner** |
| Tiêu đề | Evaluating Counterfactual Explanation Methods on Incomplete Inputs | Đúng |
| Năm | 2026 | Chapter trong **Explainable Artificial Intelligence (xAI 2026)**, eds. Barbon Junior, Hitzler, Lorena, Binder, Longo; **Communications in Computer and Information Science, vol. 3180, Springer**; năm in trên trang chapter là **2027**. Preprint arXiv 2604.08004 (2026-04-09) |
| DOI | 10.1007/978-3-032-45476-8_4 | **Đúng** (trang link.springer.com khớp tiêu đề và tác giả). Số trang chưa hiển thị — bổ sung trước camera-ready |

**Nội dung liên quan (đọc PDF arXiv):**
- 10 CF method (BinaryLinearSearch, MCE, Wachter, KDTreeNNCE, ARMIN; robust: MCER, RNCE, PROPLACE, STCE, APAS); 4 dataset continuous (Wine, Diabetes, Concrete, Power); MLP 2 lớp.
- Missingness **tổng hợp**: xoá m ∈ {1,2,3} giá trị mỗi instance "completely at random" (MCAR); xử lý bằng MICE / kNN / mean imputation.
- Metric: CF validity, recourse validity, ℓ1 cost, **LOF plausibility**.
- Kết luận: imputation ảnh hưởng validity; mọi method gặp khó với input không đầy đủ.
- **Không** xét structural missingness, skip pattern, N/A, hay shortcut.

**Đề xuất trích dẫn:** dùng bản CCIS vol. 3180 (DOI trên), ghi năm theo Springer (2027) hoặc theo năm hội nghị tuỳ template RAIDS; nếu chưa có trang, cite kèm arXiv ID.

## 2. Literature comparison matrix (theo RQ, không theo method)

Ký hiệu: ● có, ◐ một phần / định tính, ○ không.

| Tài liệu | CF vi phạm dependency (RQ1 tiền đề) | Định lượng **validity phụ thuộc vào vi phạm** (RQ1a) | Structural missingness / skip pattern | Vai trò representation / encoding (RQ1b) | So plausibility tổng quát vs knowledge (RQ1c) | Knowledge-guided mitigation (RQ2) | Kiểm soát model-evaluation budget (RQ2) | Clinical / survey tabular |
|---|---|---|---|---|---|---|---|---|
| DiCE — Mothilal et al. 2020 | ○ | ○ | ○ | ○ | ○ | ◐ (feature constraints) | ○ | ○ |
| GeCo — Schleich et al. 2021 | ◐ | ○ | ○ | ○ | ○ | ● (PLAF, GROUP) | ◐ (runtime) | ○ |
| Asael et al. 2026 | ● (55.9–100% với DiCE) | ◐ (nêu projection có thể đảo nhãn, không định lượng) | ○ | ○ | ◐ (realism metrics) | ● (DC + projection) | ◐ (runtime) | ○ |
| Pawelczyk et al. 2022 | ○ | ◐ (CF ≈ adversarial ở mức lý thuyết) | ○ | ○ | ◐ | ○ | ○ | ○ |
| Leofante et al. 2026/27 | ○ | ○ | ○ (chỉ MCAR) | ◐ (imputation ảnh hưởng validity) | ◐ (LOF) | ○ | ○ | ○ |
| Mitra et al. 2023 | ○ | ○ | ● (định nghĩa structured missingness) | ◐ | ○ | ○ | ○ | ◐ |
| CARLA — Pawelczyk et al. 2021 | ○ | ○ | ○ | ○ | ◐ (kNN/yNN plausibility metrics) | ○ | ○ | ○ |
| **Nghiên cứu này** | ● | ● (off_mask / on_literal trên cùng model) | ● (CDC codebook) | ● | ● | ● (verification tool) | ● (budget ledger, B cố định, matched search domain) | ● |

**Đọc matrix:** novelty tiềm năng tập trung ở **cột RQ1a + structural missingness + RQ1b**. Cột RQ2 đã có prior art mạnh (GeCo, Asael) → SK-DiCE chỉ là công cụ kiểm chứng; không claim method.

Tài liệu đã sàng lọc nhưng **không** đưa vào reference tối thiểu (lý do: không cần để bảo vệ claim nào): CARE (Rasouli & Yu), MACE (Karimi et al.), FACE (Poyiadzi et al.), DANCE (Bobek et al.), PACE (Iakovets et al.), ARMIN (Kanamori et al.), SAFER (Ashrah et al., XAI-KG@ISWC 2026 — validator SHACL hậu kiểm, không xét N/A hay dependence). Có thể thêm một trong số này nếu reviewer hỏi.

## 3. Bảo vệ novelty theo từng claim

| Claim dự kiến trong paper | Prior art gần nhất | Cách viết an toàn |
|---|---|---|
| Standard CF thường tạo trạng thái skip-pattern mâu thuẫn | Asael (DC violations) | "Consistent with [Asael], we observe…" — **không** phải contribution |
| Phần lớn validity của các CF này **phụ thuộc** vào trạng thái mâu thuẫn (semantic shortcut), kiểm chứng bằng intervention trên encoder | Pawelczyk (khái niệm), Asael (định tính) | "We quantify… under controlled diagnostic interventions"; nêu rõ đây là trường hợp cụ thể của off-manifold/adversarial CF |
| Representation quyết định chi phí của shortcut; thứ hạng encoding phụ thuộc generator | Leofante (MCAR imputation) | "In contrast to MCAR settings studied in [Leofante]…" |
| Plausibility tổng quát (kNN) bắt / không bắt được shortcut | CARLA metrics, Leofante (LOF) | Phụ thuộc kết quả G3, viết theo 00 §10.3 |
| Knowledge-guided generation giảm shortcut ở cùng budget | GeCo, Asael | "As expected from constraint-aware methods [GeCo, Asael]…"; trọng tâm là budget và coverage, không phải violation = 0 |

## 4. Reference list tối thiểu (đề xuất cho paper)

1. Mothilal, R. K., Sharma, A., Tan, C. (2020). Explaining Machine Learning Classifiers through Diverse Counterfactual Explanations. *FAT\* '20*. https://doi.org/10.1145/3351095.3372850
2. Schleich, M., Geng, Z., Zhang, Y., Suciu, D. (2021). GeCo: Quality Counterfactual Explanations in Real Time. *PVLDB* 14(9):1681–1693. https://doi.org/10.14778/3461535.3461555
3. Asael, A., Frost, N., Gilad, A., Deutch, D. (2026). Realistic Counterfactual Explanations via Denial Constraints. *KDD '26*, 33–44. https://doi.org/10.1145/3770855.3817712
4. Mitra, R., et al. (2023). Learning from data with structured missingness. *Nature Machine Intelligence* 5:13–23. https://doi.org/10.1038/s42256-022-00596-z
5. Pawelczyk, M., Agarwal, C., Joshi, S., Upadhyay, S., Lakkaraju, H. (2022). Exploring Counterfactual Explanations Through the Lens of Adversarial Examples: A Theoretical and Empirical Analysis. *AISTATS*, PMLR 151:4574–4594.
6. Leofante, F., Neider, D., Yalçıner, M. Evaluating Counterfactual Explanation Methods on Incomplete Inputs. In *Explainable Artificial Intelligence (xAI 2026)*, CCIS vol. 3180, Springer. https://doi.org/10.1007/978-3-032-45476-8_4
7. Pawelczyk, M., Bielawski, S., van den Heuvel, J., Richter, T., Kasneci, G. (2021). CARLA: A Python Library to Benchmark Algorithmic Recourse and Counterfactual Explanation Algorithms. *NeurIPS Datasets and Benchmarks*. arXiv:2108.00783 — **chỉ thêm** nếu cần nguồn cho kNN plausibility metric; danh sách tác giả cần đối chiếu lại trước khi dùng.
8. CDC/NCHS. NHANES 2017–2018 codebooks: PAQ_J, SMQ_J (+ DEMO_J, BPX_J, BMX_J).
9. CDC/NCHS. NHANES 2015–2016 codebooks: PAQ_I, SMQ_I (+ DEMO_I, BPX_I, BMX_I).

Tổng: 7 bài + 2 nguồn dữ liệu (8 nếu bỏ CARLA). Phù hợp short paper.

**Việc còn lại trước camera-ready (không chặn G0):** số trang của Leofante et al. trong CCIS 3180; đối chiếu pp. 33–44 của Asael trên ACM DL; tra cứu có hệ thống Scopus/ACM DL với từ khoá "skip logic / not applicable / structural zeros + counterfactual / recourse".
