# G7: Manuscript preparation — sửa theo review G6, rà soát novelty, claims–evidence

**Ngày:** 2026-12-15. **Tác giả duyệt:** "GO G7", 18:10 (giờ VN). **Không chạy thêm thực nghiệm, không đổi hypothesis.**

## 1. Sửa theo review G6

| Điểm review | Đã làm | Commit |
|---|---|---|
| Cohort J full là 5,083 (5,097 là PAQ-only theo G1) | Sửa trong `reports/G6_replication_cycle_I.md` | `485b384` |
| Inconclusive ≠ equivalent | Viết lại §0, §6 và §7 của G6 report. Paper dùng nguyên câu tác giả đề xuất | `485b384` |
| Query-key checker xác định model bằng metadata trong record | `g6_query_keys.py` đọc `clf / encoding / seed / generator` trong từng record và đếm `metadata_mismatch` khi không khớp tên file hoặc thư mục. Chạy lại: J 43,320/43,320 và I 5,220/5,220 record; 0 thiếu, 0 thừa, 0 trùng, 0 mismatch | `485b384`, outputs `117f4fa` |
| Bảo toàn nhãn encoding "nan" khi đọc CSV | `g6_analyze` đọc với `keep_default_na=False, na_values=[""]`. Chạy lại: `E2_J_vs_I.csv` đủ 18 dòng; `g6_summary.json` giữ nguyên (đã diff) | `485b384`, `117f4fa` |

## 2. Rà soát lại novelty (tra cứu 2026-12-15)

**Cách tra cứu:** web search và đọc trực tiếp trang hoặc PDF của từng tài liệu.

**Phạm vi đã xem:**
- GeCo.
- Các công trình CF dùng denial constraint.
- CF với input không đầy đủ.
- Các công trình constraint-aware CF mới năm 2025–2026.
- Thuật ngữ "semantic shortcut".

**Giới hạn:** vẫn **chưa** tra có hệ thống trên Scopus, ACM DL hay IEEE Xplore (trang ACM DL từ chối truy cập tự động). Vì vậy tiếp tục **không** dùng "first" hay "chưa ai nghiên cứu".

### 2.1 Tài liệu gần nhất

| Tài liệu | Đã xác minh | Liên quan tới claim nào | Khác biệt với paper này |
|---|---|---|---|
| **GeCo**: Schleich, Geng, Zhang, Suciu. PVLDB 14(9):1681–1693, 2021. DOI 10.14778/3461535.3461555 | Giữ như 01 §1.1 | RQ2: knowledge trong search (PLAF, @GROUP, active domain) | Không xét structural N/A hay skip pattern; không đo validity có phụ thuộc vào vi phạm hay không. Paper không có so sánh thực nghiệm với GeCo |
| **Asael, Frost, Gilad, Deutch**: Realistic CF via Denial Constraints. KDD '26, DOI 10.1145/3770855.3817712; arXiv 2608.26335 | Thứ tự tác giả theo arXiv abs. Bản HTML liệt kê tác giả theo thứ tự khác, nên cần đối chiếu với ACM DL trước camera-ready | Tiền đề "DiCE vi phạm constraint" (55.9–100% CF vi phạm ≥ 1 DC); mitigation bằng perturb-and-project | Chỉ nêu một ví dụ projection đảo nhãn, **không** định lượng tỷ lệ; không xét missing, N/A hay skip; **không** so với filter đơn giản |
| **CoDeC**: Asael, Frost, Gilad, Deutch. EDBT 2026 Demo, pp. 712–715, DOI 10.48786/edbt.2026.62 | **Mới**, chưa có trong 01 | Như trên (hệ thống demo của perturb-and-project) | Adult, NY-Housing; không xét missing; không đo dependence |
| **Leofante, Neider, Yalçıner**: Evaluating CF Methods on Incomplete Inputs. xAI 2026, CCIS 3180, DOI 10.1007/978-3-032-45476-8_4 | Giữ như 01 §1.3 | Đối chiếu cho "missingness" | Missingness tổng hợp (MCAR, 1–3 giá trị mỗi instance); feature continuous; không có structural N/A |
| **Leofante, Neider, Yalçıner**: CF for Incomplete Inputs Using Flow-Based Generative Models. xAI 2026 Late-breaking (CEUR-WS Vol-4259, paper 1) | **Mới** | Như trên, phía method | Xoá ngẫu nhiên 1 feature; impute bằng MILP + flow; không có domain rule hay skip |
| **DANCE**: Bobek, Bałec, Nalepa. arXiv 2511.20236 (submitted to IEEE) | Đã sàng lọc ở 01, nay đọc lại | RQ2: knowledge (hard filter + soft penalty) | Không xét missing; không đo validity theo vi phạm; không có health data |
| **PACE**: Iakovets et al. arXiv 2607.01306 | Như trên | RQ2: ASP rule base, generate-and-verify | Plausibility = 1 by construction (tác giả tự thừa nhận); chỉ Adult; bỏ record thiếu |
| **FCx**: Markou, Kalogeraki, Gunopulos. arXiv 2609.19383 (preprint) | **Mới** | RQ2 | VAE + hard/soft constraint; không xét missing |
| **TabSODA**: Chen, Shu, Kim, Feng (submitted STAI-X 2026) | **Mới** | Đối chiếu cho "skip pattern" | Imputation có phát hiện skip pattern (PATH, NSDUH); **không có CF**. Hữu ích để cite: skip là inapplicable, không nên impute |
| **Mitra et al. 2023**, Nature MI 5:13–23 | Giữ như 01 | Khái niệm structured missingness | Không có CF |
| Furman et al., IJCAI 2026, pp. 571–579 | Đã sàng lọc, không đưa vào | — | Plausible CF đa cấp; không xét missing hay dependence |

### 2.2 Thuật ngữ "shortcut"

- "Shortcut" đã được dùng rộng rãi cho **shortcut learning** của model (ví dụ trong vision, CF được dùng để *phát hiện* shortcut của image classifier).
- Paper này dùng nghĩa khác: **CF** đạt desired class nhờ một trạng thái record không thể tồn tại, còn model không đổi.
- Cần định nghĩa rõ ngay ở Introduction và nói rõ khác biệt với shortcut learning, để reviewer không hiểu nhầm.
- Không tìm thấy tài liệu nào dùng "semantic shortcut" cho tabular CF; nhưng như đã nói ở trên, đây không phải tra cứu có hệ thống.

### 2.3 Đánh giá novelty sau rà soát

| Thành phần | Có prior art? | Cách viết |
|---|---|---|
| CF vi phạm domain constraint | **Có** (Asael; CoDeC; GeCo motivation) | "Consistent with prior findings [Asael]…" — không phải contribution |
| **Định lượng validity phụ thuộc vào trạng thái vi phạm** bằng intervention trên encoder, cùng model (SDR) | Không thấy. Asael chỉ có ví dụ định tính; Pawelczyk ở mức lý thuyết | Contribution chính. Viết "we quantify", không viết "first" |
| **Structural N/A / skip pattern** trong CF | Không thấy (Leofante: MCAR; TabSODA: imputation, không có CF) | Contribution chính (setting) |
| Shortcut lặp lại qua 3 encoding và 2 cycle độc lập | Không thấy | Contribution (evidence) |
| kNN plausibility bỏ sót shortcut | Có liên quan (CARLA metrics, LOF trong Leofante), nhưng không thấy ai đo trên loại vi phạm này | Contribution phụ; giới hạn ở cấu hình đã kiểm chứng |
| Knowledge-guided generation | **Có** (GeCo, DANCE, PACE, Asael, FCx) | Không claim. SK-DiCE chỉ là công cụ kiểm chứng: constructor và filter trên **cùng base sampler**, cùng ledger |
| Constructor vs filter trên cùng sampler, có budget ledger | Không thấy so sánh trực tiếp. Asael không so với filter | Có thể nêu như thiết kế đánh giá, không phải method. Kết quả: coverage gain không replicate; trade-off chi phí và proximity replicate |

**Kết luận:** novelty vẫn nằm ở RQ1, gồm định lượng dependence và setting structural N/A. Chưa thấy prior art nào trùng. Rủi ro lớn nhất là reviewer coi đây là "một trường hợp riêng của off-manifold CF" (Pawelczyk). Câu trả lời: paper đóng góp cách đo cụ thể và có thể kiểm chứng bằng codebook, cùng bằng chứng replicate trên hai cycle, chứ không phải khái niệm mới.

### 2.4 Đề xuất cập nhật reference (chờ tác giả duyệt)

- **Thêm:**
  - CoDeC (EDBT 2026 Demo): cùng nhóm với Asael, củng cố việc paper đã biết dòng perturb-and-project.
  - TabSODA: tuỳ chọn, chỉ nếu cần nguồn cho việc skip pattern là inapplicable, không phải missing. Bài vẫn đang ở trạng thái submitted.
- **Không thêm:** FCx, DANCE, PACE, flow-based Leofante. Có thể nhắc trong một câu "knowledge-guided generators [GeCo, Asael, …]" nếu còn chỗ.
- Một câu về shortcut learning có thể cần một reference (ví dụ Geirhos et al. 2020, Nature MI). **Chưa xác minh trong phiên này**, cần kiểm tra trước khi cite.

## 3. Claims–evidence matrix

Ở `paper/claims_evidence.md`, gồm:
- 11 claim RQ1;
- 12 claim RQ2;
- danh sách các claim không được viết;
- vị trí của các limitation bắt buộc trong paper.

## 4. Manuscript

Bản nháp ở `paper/manuscript_draft.md` (tiếng Anh).

**Định dạng:** chưa tìm được CFP chính thức của RAIDS 2027 (page limit, template). Bản nháp khoảng 3,000 từ cộng 2 bảng, nhắm khoảng 6 trang theo template hai cột. Cần tác giả xác nhận giới hạn trước khi cắt gọt.

## 5. Kiểm tra theo 03 §G7

| Điều kiện | Trạng thái |
|---|---|
| 1. Mỗi claim ánh xạ tới bảng hoặc file có denominator và CI | Đạt (claims–evidence matrix) |
| 2. Không có "first", "novel method", "state-of-the-art"; SK-DiCE là mechanism verification tool | Đạt trong bản nháp (đã grep) |
| 3. Mọi deviation có trong supplementary | DEVIATIONS #2 và #3 đã liệt kê trong §7 của bản nháp |
| 4. Có đủ các limitation bắt buộc | Đạt (§6 của bản nháp; bảng D trong matrix) |
| 5. Reference đã xác minh, kể cả số trang | **Chưa đủ:** Leofante CCIS chưa có số trang; thứ tự tác giả Asael cần đối chiếu ACM DL; Pawelczyk 2022 và Mitra 2023 giữ theo 01 |

## 6. Quyết định đề xuất

G7 ở trạng thái **draft sẵn sàng để tác giả review**. Mục 5 của 03 §G7 còn mở (số trang Leofante, thứ tự tác giả Asael). Không cần thêm thực nghiệm nào.

## 7. Cập nhật lần 2: LaTeX theo LNICST, xác minh reference và CFP (2026-12-15, tối)

**Bản thảo LaTeX:** `paper/latex/main.tex` + `references.bib`. Dùng `llncs.cls` 2.20 trong kit của tác giả.
- Compile sạch (pdflatex + bibtex), không có warning hay overfull. `main.pdf` dài **8 trang**, gồm khoảng 7 trang nội dung và references.
- Văn phong: câu ngắn, tiếng Anh mức B2.
- Bản PDF đã anonymize.
- Có Acknowledgments (AI-use disclosure) và Disclosure of Interests.
- **Ghi chú kỹ thuật:** kit 2.20 không có environment `credits`, nên dùng `\subsubsection*`.
- `paper/manuscript_draft.md` là bản cũ (v0.1), đã được thay bằng LaTeX v0.2.

**CFP RAIDS 2027** (đọc trực tiếp https://raids.eai-conferences.org/2027/call-for-papers/):

| Mục | Nội dung |
|---|---|
| Short paper | 6–11 trang, **không tính** appendices và references |
| Format | Springer LNICST Authors' Kit |
| Ngôn ngữ, ẩn danh | Tiếng Anh; PDF anonymized; nộp qua EAI Confy+ |
| Deadline | 01/01/2027 |
| Notification | 07/02/2027 |
| Camera-ready | 16/02/2027 |
| Hội nghị | 10–12/03/2027, Đà Nẵng, hybrid |
| AI-use | Dùng LLM phải ghi trong Acknowledgements; copy editing bằng AI thì không cần khai |

**Reference đã xác minh** (Crossref API, trang publisher hoặc trang proceedings):

| Ref | Kết quả |
|---|---|
| Asael et al., KDD '26 | Thứ tự tác giả theo **Crossref: Asael, Deutch, Frost, Gilad** (bản arXiv abs ghi Asael, Frost, Gilad, Deutch). Trang 33–44, Proc. 32nd ACM SIGKDD V.2. Dùng thứ tự theo Crossref |
| Leofante et al. | CCIS 3180, **pp. 62–75**, online 18/11/2026, năm in 2027 |
| Thieu, IJMI | **219**, 106555 (2026), một tác giả (Van Thieu). Dữ liệu BRFSS 2021, external validation trên 2015; DiCE 0.12; taxonomy hướng can thiệp. Khác với paper này: chọn trạng thái *có thể tồn tại nhưng không nên khuyến nghị*, so với trạng thái *bảng hỏi không thể tạo ra* |
| de Oliveira & Martens | Applied Sciences 11(16):7274, 2021. Có kiểm tra CF vi phạm realistic space (min/max, binary, one-hot) và đo coverage giảm khi bắt buộc realistic; **không** đo validity phụ thuộc vào vi phạm |
| CARE (Rasouli & Yu) | IJDSA **17(1):13–38**, 2024 (online 2022) |
| CARLA | NeurIPS Datasets & Benchmarks 2021, Vol. 1; tác giả Pawelczyk, Bielawski, Van den Heuvel, Richter, Kasneci |
| Pawelczyk et al. | AISTATS 2022, PMLR 151:4574–4594 |
| Mothilal et al. | FAT* 2020, pp. 607–617 |
| Mitra et al. | Nature MI 5(1):13–23 (20 tác giả) |

**Thay đổi so với đề xuất trước:**
- Bỏ CoDeC và các preprint (DANCE, PACE, FCx, TabSODA), theo bản audit của tác giả.
- Không dùng Geirhos: khác biệt với shortcut learning được viết trong một câu, không cần cite.

**03 §G7, điều kiện 5:** đạt cho mọi reference trong `references.bib`. CDC documentation được cite bằng URL của PAQ và SMQ cho cả hai cycle.

## 8. Bản v0.3 theo review v0.2 của tác giả

`paper/latex/main.tex` v0.3, compile bằng pdflatex + bibtex:
- 0 warning, 0 overfull.
- Tổng 12 trang. Nội dung chính khoảng 10 trang (Conclusion kết thúc ở trang 10). Acknowledgments, Disclosure of Interests và References ở trang 11–12; theo CFP, các mục này không tính vào giới hạn 6–11 trang.
- Bản PDF ẩn danh.

Không chạy thêm thực nghiệm. Figure 3 vẽ bằng TikZ, sinh từ `reports/g6/E1_J_vs_I.csv` qua `scripts/g7_figures.py`.

| # | Yêu cầu | Đã sửa |
|---|---|---|
| 1 | SVC 1.0 by construction | Dùng nguyên câu tác giả đề xuất: "Semantic consistency is enforced by construction. The observed 100% SVC additionally reflects…" |
| 2 | Frozen statement | Viết lại: RQ, endpoint, ngưỡng, decision rule và analysis plan được freeze; code viết và test theo gate |
| 3 | Band | better: L > 0 và Δ ≥ δ. worse: U < 0 và Δ ≤ −δ. equivalent: −δ ≤ L, U ≤ δ. Còn lại là inconclusive. Thêm định nghĩa Narrowed và Hold |
| 4 | DEVIATIONS | Liệt kê #1 (loader XPT), #2 (stall guard, state identity 1e-4) và #3 (bỏ GeCo) |
| 5 | Model evaluations | Định nghĩa theo candidate row (một batch 100 dòng tính là 100). Setup KD-tree của Genetic tính riêng, mỗi model một lần. Filter reject không tính vào budget |
| 6 | p_f | "predicted probability… model score, not a calibrated clinical risk" |
| 7 | Proximity penalty | Viết là "a likely reason… consistent with… we did not test this explanation directly" |
| 8 | Methodology | Thêm: split stratified 70/30; định nghĩa ba encoding (median và mode tính trên train); công thức L1 (Eq. 3); số người có query; matched search (seed, raw stream chung, stopping rule, common-prefix đã test); pseudocode T (Fig. 2); cấu hình kNN |
| 9 | Figures | Fig. 1: diagnostic minh hoạ (ghi rõ không phải người thật, xác suất là giả định). Fig. 3: forest plot J vs I |
| 10 | Cận dưới của E2 | Bảng 2 có đủ 6 cell × 2 cycle với CI đồng thời; text nêu .553 (J) và .539 (I) |
| 11 | AI-use | Dùng nguyên câu tác giả đề xuất (Claude, ChatGPT). Tác giả cần xác nhận mức độ review thực tế |
| 12 | Số liệu | Đối chiếu từng số với `paper/claims_evidence.md` và các CSV gốc |

## 9. Bản submission v1.0 (frozen), sau các sửa nhỏ cuối cùng của tác giả

| # | Yêu cầu | Đã sửa |
|---|---|---|
| 1 | Encoder gốc và masking | Thêm đoạn giải thích: encoder gốc coi child là N/A theo **giá trị** (= ⊥); diagnostic `m` encode mọi child **inactive** thành N/A, bất kể giá trị |
| 2 | P1 | Thêm câu: trên mọi factual record, hai diagnostic encoding cho prediction giống hệt ở 60/60 model, max \|Δp\| = 0. Nguồn: `p1_check.csv` của J và I; `check_P1` chạy trên toàn bộ cohort. Thêm dòng A0 vào claims–evidence matrix |
| 3 | KD-tree setup | "builds a KD-tree from model predictions on the training data (3,558 rows on J; 3,781 on I)… recorded separately and never counted toward a query's evaluation budget". Đã kiểm tra log: J 111/111 và I 60/60 file ghi đúng số dòng train. Cache nằm trong `DiceRunner`, nên với multiprocessing KD-tree có thể được dựng lại mỗi lần tạo runner. Việc này chỉ ảnh hưởng tốc độ, không ảnh hưởng kết quả hay budget. Paper không còn câu "once per model" |
| 4 | "Hơn một nửa" | Viết là point estimate > 0.5 ở mọi cell; báo thêm khoảng cận dưới CI đồng thời: J .457–.707, I .459–.660 |
| 5 | Phạm vi co-success | Khi so evaluations và proximity, text nói rõ "on queries where both methods found a CF" (Results và Discussion) |
| 6 | Ablation | "K2 and K3 together on top of K1"; riêng K3 ≤ .014 (equivalent) |
| 7 | Fig. 1 | Caption ghi: xác suất là giả định; các feature không hiển thị có thể khác giữa query và CF nhưng được giữ nguyên khi reset |
| — | Claim về kNN | Abstract, Discussion và Conclusion giới hạn ở "the kNN check we tested (k = 5, 95th-percentile threshold)" |

**Final checklist:**

| Hạng mục | Kết quả |
|---|---|
| Compile | pdflatex + bibtex; 0 warning, 0 overfull; 3 underfull nhẹ ở danh sách contributions (không ảnh hưởng hiển thị) |
| Số trang | Tổng 12 trang. Nội dung chính khoảng 10.3 trang (Conclusion sang đầu trang 11), dưới giới hạn 11 trang của CFP. Acknowledgments, Disclosure và References không tính |
| Ẩn danh | Author là "Anonymous". PDF metadata chỉ có Creator = TeX và Producer = pdfTeX-1.40.25, không có Title hay Author. Text không chứa tên, tổ chức hay link repo |
| Fonts | 25/25 font được embed |
| References | 12 entry, tất cả đều được cite, bibtex không cảnh báo. Metadata đã xác minh (§7) |
| Figures | Vector (TikZ), đen trắng, chữ ≥ 6 pt. Đã kiểm tra trực quan bản render |
| AI-use | Giữ nguyên câu tác giả đã duyệt. **Tác giả tự xác nhận** mức độ review |

**Cần tác giả làm khi nộp** (Confy+): điền thông tin tác giả trên hệ thống; ở bản camera-ready thì bỏ ẩn danh và đổi link repo.
