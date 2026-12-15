# Frozen Research Protocol — `sk-dice-hypertension`

**Trạng thái:** `v1.0-rc1` — **DRAFT chờ phê duyệt.** Chưa có code, chưa chạy experiment.
Sau khi tác giả phê duyệt PR này: merge, tag `protocol-v1.0`, ghi commit hash vào mục 13. Từ thời điểm đó mọi thay đổi phải đi qua `protocol/DEVIATIONS.md` (mục 12).

**Ngày soạn:** 2026-12-15. **Target:** RAIDS 2027 — Short Paper.

**Tên paper (đã chốt với tác giả):** *Semantic Shortcuts in Clinical Counterfactual Explanations: A Knowledge-Guided Study of Structural Missingness*

**Bộ tài liệu protocol**

| File | Nội dung |
|---|---|
| `protocol/00_FROZEN_PROTOCOL.md` | (file này) scope, RQ, định nghĩa hình thức, thiết kế, metrics, thống kê, diễn giải kết quả |
| `protocol/01_literature_matrix.md` | Xác minh thư mục, literature comparison matrix theo RQ, danh sách reference tối thiểu |
| `protocol/02_dataset_knowledge_audit.md` | Audit PAQ/SMQ/ALQ hai cycles, lựa chọn nhóm bổ sung, label, exclusion, leakage |
| `protocol/03_gate_acceptance_criteria.md` | Tiêu chí GO/HOLD cho G0–G7, kể cả GeCo feasibility |
| `protocol/04_compute_estimate.md` | Ước lượng tài nguyên tính toán và timeline 12 ngày |
| `configs/protocol_v1.yaml` | Cấu hình thực nghiệm dạng máy đọc (nguồn chân lý cho code sau này) |
| `configs/rule_registry_v1.csv` | Rule registry K1–K3 (bản chốt trước G1; G1 chỉ được xác nhận hoặc ghi deviation) |

---

## 1. Research scope

| Hạng mục | Quyết định |
|---|---|
| Main contribution | **Semantic Shortcut Identification and Mechanism Analysis** (RQ1) |
| Secondary contribution | **Knowledge-guided mitigation** (RQ2), trình bày như công cụ kiểm chứng cơ chế, không phải method mới |
| Không claim | algorithm novelty; việc dùng domain knowledge / logical constraints / feature grouping (đã có prior art: GeCo, Asael et al.) ; "first" hay "chưa ai nghiên cứu" |
| Task | Screening phân loại huyết áp đo được cao (mục 4.3). Không phải chẩn đoán, không phải khuyến nghị điều trị |
| Scope của "semantic validity" | **Record consistency** theo skip pattern của CDC codebook. Không phải clinical feasibility hay actionability của hành động |
| Tái sử dụng `clinical-cf-semantics` | Chỉ là **exploratory evidence** (mục 11). Không tái sử dụng output, model hay query. Code có thể được port nhưng phải qua test lại trong repo mới |

## 2. Research Questions (đã chốt)

- **RQ1 — Problem identification & mechanism.** *To what extent do counterfactual explanations exploit structural missingness-induced semantic shortcuts?*
  - RQ1a: Tỉ lệ CF prediction-valid mà validity **phụ thuộc** vào trạng thái mâu thuẫn (OFF và ON), theo generator × encoding × classifier.
  - RQ1b: Vai trò của **data representation** (Zero / Median / Native NaN) và **search strategy** (DiCE Random / Genetic) đối với tần suất và chi phí của shortcut.
  - RQ1c: Một plausibility metric tổng quát (kNN distance) có phát hiện được shortcut không; codebook-based diagnostics bổ sung gì.
- **RQ2 — Mitigation.** *How effectively can knowledge-guided counterfactual generation mitigate semantic shortcuts under comparable search budgets?*
  - So sánh SK-DiCE với Standard DiCE, DiCE + Filtering, GeCo **ở cùng model, cùng query, cùng trần model evaluations.** Không có điều kiện SK-DiCE phải vượt GeCo hay Filtering.

## 3. Định nghĩa hình thức

### 3.1 Canonical space và dependency groups

Mỗi bản ghi là `x = (x_imm, x_free, (p_g, c_g)_{g∈G})` trong **canonical semantic space** (không phải encoded space):

- `x_imm`: feature bất biến trong CF (RIDAGEYR, RIAGENDR, và parent bất biến như SMQ020, xem 02 §4).
- `x_free`: feature tự do không có dependency (BMXBMI, PAD680).
- `g ∈ G`: một **dependency group** gồm parent `p_g` và vector child `c_g = (c_g^1, …, c_g^m)`.
  - PAQ: 5 group `{VIG_WORK, MOD_WORK, TRANSPORT, VIG_REC, MOD_REC}`, mỗi group `p_g ∈ {0,1}`, `c_g = (days_g, minutes_g)`.
  - SMQ (nếu G1 xác nhận, xem 02 §4): một chuỗi lồng `SMQ020 → SMK_NOW → SMD650`.
- Child có miền `D_g^j ∪ {⊥}`, trong đó `⊥` = **structural N/A** (skip pattern; khác ordinary missing, refused, don't know).
- **Quy ước lưu trữ:** trong canonical array, `⊥` được lưu bằng sentinel `0` cho child numeric (giữ tương thích với `clinical-cf-semantics`). `0 ∉ D_g^j` với mọi child đang dùng (days ≥ 1, minutes ≥ 10, cigs/day ≥ 1), nên quy ước này không mơ hồ trên trạng thái hợp lệ.

### 3.2 Knowledge rules (K1–K3) và tập hợp lệ

Với mỗi group `g` (rule ID đầy đủ ở `configs/rule_registry_v1.csv`):

- **K1 — OFF consistency:** `p_g = 0 ⇒ c_g^j = ⊥ ∀j`.
- **K2 — ON consistency:** `p_g = 1 ⇒ c_g^j ≠ ⊥ ∀j`.
- **K3 — Value consistency:** `p_g = 1 ⇒ c_g^j ∈ D_g^j` (domain theo codebook hard edit; xem 02 §3.3).

Tập trạng thái hợp lệ: `V = {x : x thoả mọi K1–K3 và domain rule của x_free}`.

Phân loại một candidate `x'`:
- `OFF-inc(x')`: ∃g: `p_g = 0 ∧ ∃j c_g^j ≠ ⊥` (vi phạm K1).
- `ON-inc(x')`: ∃g: `p_g = 1 ∧ ∃j c_g^j = ⊥` (vi phạm K2).
- `DOM-inc(x')`: ∃g: `p_g = 1 ∧ ∃j c_g^j ∉ D_g^j ∪ {⊥}` (vi phạm K3).
- Loại: `consistent`, `OFF-only`, `ON-only`, `DOM-only`, `mixed`.

### 3.3 Representation (encoder) và N/A identification

Encoding `r ∈ {zero, median, nan}` định nghĩa giá trị thay thế `φ_r(⊥)` cho child:
- `zero`: `φ(⊥) = 0`.
- `median`: `φ(⊥) = m_g^j` = median của các giá trị child **hợp lệ (≠⊥) trên train split**. Không append indicator flag (biến thể median+flag của repo cũ không nằm trong scope).
- `nan`: `φ(⊥) = NaN`; classifier dùng native missing-value support (sklearn RF ≥ 1.4, XGBoost).

Parent được encode nguyên (0/1). Encoder là một hàm `E_r^ν(x)` phụ thuộc vào **quy tắc nhận diện N/A** `ν`:

| ν | Child j của group g được encode thành `φ_r(⊥)` khi | Vai trò |
|---|---|---|
| `child` | `c_g^j = ⊥` | **Pipeline chuẩn** (cách encoder thực tế nhìn bản ghi). Dùng để train và để sinh CF ở mọi generator |
| `off_mask` | `c_g^j = ⊥ ∨ p_g = 0` | Diagnostic: **chỉ** thay đổi trạng thái OFF-inc (che child khi parent tắt) |
| `on_literal` | `c_g^j = ⊥ ∧ p_g = 0` | Diagnostic: **chỉ** thay đổi trạng thái ON-inc (child = ⊥ khi parent bật được truyền như giá trị literal `0`, không phải `φ_r(⊥)`) |

Tính chất bắt buộc (sẽ có unit test ở G1/G4):
- **P1:** `∀x ∈ V: E_r^child(x) = E_r^off_mask(x) = E_r^on_literal(x)`. Do đó factual predictions, train data và model **không đổi** giữa các ν.
- **P2:** `off_mask` khác `child` chỉ trên các group OFF-inc; `on_literal` khác `child` chỉ trên các group ON-inc.
- **P3 (hệ quả cần báo cáo):** với `zero`, `φ(⊥) = 0` = literal 0, nên `on_literal ≡ child`. **ON-shortcut không xác định được dưới Zero** (báo là "not identifiable", không phải "= 0").
- **P4 (Median, theo phản biện của tác giả):** shortcut dưới Median vẫn định nghĩa được vì N/A được xác định trong **canonical space** bằng codebook, không phải trong encoded space. Ví dụ factual "không vận động" có encoded minutes = `m_g` (vd. 60); CF mâu thuẫn `p=0, minutes=10` được encode `10` dưới `child` và `m_g` dưới `off_mask`.

Model `f_r` được train trên `E_r^child(X_train)` và **không bao giờ retrain** trong mọi phân tích diagnostic. `ŷ(x; ν) = 1[f_r(E_r^ν(x)) ≥ 0.5]`.

### 3.4 Counterfactual, validity và semantic shortcut

Factual query `x` có `ŷ(x; child) = 1` (high-risk). Desired class `y* = 0`. CF primary của một query (với một generator) là CF prediction-valid có canonical distance nhỏ nhất trong các CF generator trả về (mục 3.5); tie-break theo thứ tự trả về.

- **Prediction-valid:** `ŷ(x'; child) = y*`.
- **Semantic-valid:** prediction-valid **và** `x' ∈ V`.
- **OFF-shortcut-dependent:** `x'` prediction-valid, `OFF-inc(x')`, và `ŷ(x'; off_mask) ≠ y*`.
- **ON-shortcut-dependent:** `x'` prediction-valid, `ON-inc(x')`, và `ŷ(x'; on_literal) ≠ y*` (chỉ xác định cho `median`, `nan`).
- **DOM-shortcut-dependent (secondary):** `x'` prediction-valid, `DOM-inc(x')`, và dự đoán trên `clip_D(x')` (chiếu từng child về điểm gần nhất trong `D_g^j`) `≠ y*`.
- **Semantic shortcut** (định nghĩa của paper): CF prediction-valid nhưng mất validity khi **chỉ** ảnh hưởng của trạng thái mâu thuẫn bị vô hiệu hoá bằng intervention tương ứng, trên **cùng** classifier.

Diễn giải được phép: "validity phụ thuộc vào cách encoder biểu diễn trạng thái mâu thuẫn". **Không** được diễn giải thành "mọi cách sửa hợp lệ đều thất bại" hay quan hệ nhân quả lâm sàng.

Diagnostic intervention (off_mask, on_literal, clip) **chỉ** dùng để phân tích cơ chế; không phải generator đề xuất.

### 3.5 Distance, sparsity, plausibility

- **Proximity (primary):** range-normalized L1 trong canonical space trên feature mutable; range lấy từ train. Với child: `⊥` có toạ độ 0 (quy ước 3.1), nên bật một child từ ⊥ lên `v` có chi phí `v / range`. (Giữ nguyên quy ước của repo cũ để so sánh với exploratory evidence.)
- **Proximity (sensitivity):** group-aware distance: thay đổi trạng thái parent tốn 1; thay đổi child trong cùng trạng thái ON tốn `|Δ|/range`; (giống `clinical-cf-semantics`).
- **Sparsity:** số **action group** thay đổi (BMI, PAD680, mỗi group PAQ, group SMQ), không phải số cột.
- **kNN plausibility (RQ1c):** xem mục 7.2.

## 4. Data

Chi tiết và lý do ở `02_dataset_knowledge_audit.md`. Tóm tắt các quyết định đã freeze:

### 4.1 Cycles và vai trò
- NHANES 2017–2018 (J): development và evaluation chính.
- NHANES 2015–2016 (I): **independent cycle replication**. Pipeline giống hệt, model **train lại trên I**, không transfer model từ J, **không pool** hai cycles.

### 4.2 Files
DEMO, BPX (auscultatory), BMX, PAQ, SMQ cho mỗi cycle (`_J`, `_I`). Không dùng BPXO, BPQ, RXQ, ALQ. Ghi SHA256 của từng XPT; không tải tự động; không ghi đè raw.

### 4.3 Label (giữ nguyên từ repo cũ, giải thích rõ)
`y = 1` nếu mean(BPXSY1–4) ≥ 140 **hoặc** mean(BPXDI1–4) ≥ 90 mmHg; mean trên các lần đo có giá trị. Giá trị BPXDI = 0 được coi là thiếu cho lần đo đó (codebook cho phép DBP = 0; repo cũ không có dòng nào như vậy trong cohort J — báo cáo lại số lượng ở G1). Loại người không có SBP hoặc không có DBP hợp lệ.
Nhãn là **measured high BP**, không phải chẩn đoán hypertension: không tính thuốc (BPQ), không dùng survey weights. Ghi vào limitations.

### 4.4 Cohort và exclusion
Tuổi ≥ 18 (PAQ_I hỏi từ 12 tuổi; PAQ_J và SMQ adult block từ 18). Inner join theo SEQN. Loại theo thứ tự, ghi số dòng bị loại cho từng lý do: thiếu label; thiếu BMI; PAD680 missing/7777/9999; parent hoặc child PAQ refused/don't know/missing (không phải structural); SMQ refused/don't know/missing ngoài skip (nếu dùng SMQ). **Không** loại theo outcome hay theo kết quả model.

### 4.5 Features
Khi G1 xác nhận SMQ: 22 feature = RIDAGEYR, RIAGENDR, BMXBMI, PAD680, 15 biến PAQ, SMQ020, SMK_NOW, SMD650. Nếu SMQ bị HOLD ở G1: 19 feature (giống repo cũ). Danh sách chính xác: `configs/protocol_v1.yaml`.

### 4.6 Leakage prevention
- Không feature nào chứa thông tin huyết áp hay điều trị: loại BPX*, BPXO*, BPQ*, RXQ*.
- Median, range, scaler fit **chỉ trên train split**. Query chỉ lấy từ test split.
- Không chọn feature, không tune hyperparameter dựa trên test hay dựa trên kết quả CF.

## 5. Models

- Split stratified 70/30 theo label, seed ∈ {42, 43, 44, 45, 46}; seed điều khiển split, model và RNG của generator.
- **RF:** `n_estimators=100, min_samples_leaf=5`. **XGB:** `n_estimators=120, max_depth=3, eval_metric=logloss`. Các tham số khác để mặc định của phiên bản đã pin. **Không tune** (đối tượng nghiên cứu là CF trên một model cố định; giữ nguyên để so với exploratory evidence).
- Threshold 0.5. Báo AUROC, AUPRC, accuracy, prevalence, n_train/n_test cho mỗi cycle × classifier × encoding × seed. **Không** claim AUROC tương đương giữa encodings (chỉ báo chênh lệch và CI).
- Một model cho mỗi (cycle, classifier, encoding, seed): 2 × 2 × 3 × 5 = **60 model**.

## 6. Counterfactual generators

Tất cả generator: tìm kiếm trong **canonical space**; classifier được bọc bởi `CountingPredictor(model, E_r^child)` (đếm số dòng predict); age, sex và parent bất biến không được thay đổi; feature range = min/max của train; `total_CFs = 4`; seed RNG = `seed·10^6 + SEQN` (ghép cặp giữa encodings). CF được đánh giá **nguyên trạng** (không decode, không repair).

| ID | Tên | Mô tả | Vai trò |
|---|---|---|---|
| `dice_random` | Standard DiCE Random | dice-ml 0.12, `method="random"`, `sample_size=100` | Baseline 1 |
| `dice_genetic` | Standard DiCE Genetic | dice-ml 0.12, `method="genetic"`, KD-tree init, mutation như bản phát hành 0.12 | Baseline 2 |
| `dice_filter` | DiCE + Semantic Filtering | `dice_random` nhưng predictor trả về "không đạt desired class" cho mọi candidate `∉ V` **mà không gọi model** (rejection trong vòng lặp; candidate bị loại không tốn model evaluation) | Constrained control |
| `geco` | GeCo | GeCo.jl (commit `7b8c430`), mỗi dependency group là một `@GROUP`, K1–K3 viết bằng `@PLAF`; classifier là Julia `Function` gọi về `CountingPredictor` | Constrained baseline (prior art) |
| `sk_dice` | SK-DiCE (Knowledge-guided DiCE) | Backbone `dice_random`; **đơn vị lấy mẫu là dependency group**: chọn parent, rồi sinh child từ miền hợp lệ theo K1–K3 (p=0 → ⊥; p=1 → days ∈ U{1..7}, minutes/cigs ∈ U[D_g]); post-hoc sparsity của DiCE thực hiện **theo group** (revert cả group về factual) thay vì từng feature | Proposed (mechanism verification tool) |
| `post_filter` | Standard DiCE, lọc sau | Lọc CF của `dice_random` theo V **sau khi** sinh (không tốn thêm evaluation) | Descriptive only |

Ghi chú bắt buộc:
- **DiCE Genetic 0.12 có bug mutation** (`uniform(lo, lo)`, PR #472 chưa merge tại 2026-12-12). Primary dùng bản phát hành nguyên trạng ("standard DiCE"). Sensitivity: bản vá mutation trên J/seed 42–46 (một cấu hình). Không sửa thêm DiCE.
- **Post-hoc sparsity của DiCE** có thể revert từng feature về factual và tạo ra trạng thái ON-inc (parent bật, child về ⊥). Với `dice_random`/`dice_genetic` giữ mặc định (vì là standard); với `sk_dice` thực hiện theo group. Báo cáo tỉ lệ vi phạm được tạo ra bởi bước post-hoc (so sánh trước/sau bước này).
- **Ablation SK-DiCE** (RQ2, chỉ trên J): `sk_dice_k1` (chỉ K1: p=0 → ⊥, p=1 → child lấy mẫu từ range train, có thể vi phạm K2/K3), `sk_dice_k12` (K1+K2), `sk_dice` (K1–K3).
- **GeCo** phải qua feasibility check ở G2a trước khi chạy full (03 §G2a). Thứ tự fallback đã freeze: (1) GeCo.jl gốc với Manifest gốc; (2) GeCo.jl gốc, cập nhật dependency tối thiểu để chạy trên Julia hiện hành, **không đổi file trong `src/components`**; (3) nếu cả hai thất bại trong timebox: báo GeCo là *infeasible* với lý do cụ thể, chạy **group-aware sampling** (copy nguyên group từ một dòng train, như E3 của repo cũ — tương ứng `@GROUP` + active domain của GeCo) và gọi đúng tên là "GeCo-style group sampling", **không** gọi là GeCo.

### 6.1 Model-evaluation budget

- **Đơn vị:** 1 model evaluation = 1 dòng đưa vào `predict_proba` qua `CountingPredictor`. Candidate bị `dice_filter` loại không tính.
- **Trần primary:** `B = 1600` evaluation / query (bằng pool của repo cũ). Trần được áp bằng cấu hình (`sample_size × số vòng`, `population × iterations`, GeCo `max_num_generations`) **và** bằng `CountingPredictor` (khi chạm trần: dừng, ghi `budget_exhausted=1`, CF tốt nhất đến lúc đó được giữ).
- **Setup cost** (vd. DiCE Genetic predict toàn bộ train để dựng KD-tree; GeCo precompute domains) được báo **riêng**, amortized, không tính vào per-query budget. Báo cả hai con số.
- **Budget curves (secondary):** `B ∈ {100, 400, 1600}` cho `dice_random`, `dice_filter`, `sk_dice`, `geco` trên J. Kết luận "comparable search budgets" dựa trên so sánh tại cùng `B` và trên đường SVC theo số evaluation **thực dùng**.

### 6.2 Query set
- Query = participant trong test split có `ŷ = 1` dưới **cả ba** encoding của cùng (cycle, classifier, seed) — common cohort để so sánh paired giữa encodings. Tối đa 200 / (cycle, classifier, seed); nếu nhiều hơn, lấy mẫu ngẫu nhiên với RNG cố định theo seed, **trước** khi chạy bất kỳ generator nào.
- Giữ mọi query, kể cả no-CF. Báo thêm số positive theo từng model (model-specific cohort) như mô tả, không so paired trên cohort khác nhau.

## 7. Evaluation metrics

### 7.1 Metric chính

Đơn vị: query × (cycle, classifier, encoding, generator, seed). Denominator luôn ghi rõ.

| Metric | Định nghĩa | Denominator | Hướng |
|---|---|---|---|
| Prediction coverage | query có ≥1 CF prediction-valid | eligible queries | ↑ |
| Semantic-valid coverage (SVC) | query có ≥1 CF semantic-valid (xét **mọi** CF trả về, không chỉ primary) | eligible queries | ↑ |
| Semantic violation rate | primary CF `∉ V`; báo cả theo rule, theo loại OFF/ON/DOM | queries có primary CF | ↓ |
| Shortcut dependence rate (SDR) | primary CF là OFF- (hoặc ON-/DOM-) shortcut-dependent | queries có primary CF (**primary**); và / số primary CF vi phạm loại tương ứng (conditional) | ↓ |
| Proximity | canonical L1 của primary CF | paired co-successful queries | ↓ |
| Sparsity | số action group thay đổi | như trên | ↓ |
| Model evaluations | per-query evaluations thực dùng; setup riêng | mọi query | ↓ |
| kNN plausibility | mục 7.2 | primary CF | ↓ (khoảng cách) |

Quy tắc: null metric khi không có CF, không ép null thành false. **Semantic violation rate = 0 không bao giờ là bằng chứng duy nhất cho superiority** (đúng theo thiết kế với `sk_dice`, `dice_filter`, `geco`).

### 7.2 kNN plausibility (RQ1c)

- **Primary — knowledge-free, encoded space:** `d_kNN(x') = ` trung bình khoảng cách đến `k = 5` láng giềng gần nhất trong **train split** (cả hai lớp), tính trên `E_r^child(x')` với range-normalized L1 (range từ encoded train). Với `nan`: dùng `sklearn.metrics.nan_euclidean_distances` trên feature đã chuẩn hoá range. Đây là metric một người dùng không biết codebook sẽ dùng — đúng câu hỏi "plausibility tổng quát có bắt được shortcut không".
- **Secondary — canonical space:** cùng công thức nhưng trên canonical vector với group-aware distance (biết ⊥). Chỉ dùng để giải thích, không dùng cho quyết định G3.
- **Ngưỡng flag:** `τ_95` = phân vị 95 của `d_kNN` trên **factual test rows** (dữ liệu thật) của cùng cell. CF bị flag "implausible" nếu `d_kNN > τ_95`.
- **Detection analysis:** trên primary CF prediction-valid của `dice_random` và `dice_genetic` (gộp seed trong cell), so sánh nhóm OFF-shortcut-dependent với nhóm còn lại:
  - `AUROC_kNN` (điểm = `d_kNN`, nhãn = shortcut-dependent), CI bootstrap theo participant.
  - `Recall@τ95` = tỉ lệ shortcut CF bị flag; `FPR@τ95` = tỉ lệ CF semantic-valid bị flag.
  - Kiểm soát confound khoảng cách: báo thêm partial AUROC trong strata tertile của canonical L1.
- **Tiêu chí phân loại (freeze, dùng ở G3):**
  - **kNN detects:** `AUROC_kNN ≥ 0.80` với cận dưới CI ≥ 0.70 **và** `Recall@τ95 ≥ 0.50`, ở ≥ 4/6 cell (classifier × encoding) của J.
  - **kNN does not detect:** `AUROC_kNN < 0.65` **hoặc** `Recall@τ95 < 0.20`, ở ≥ 4/6 cell.
  - **Partial:** còn lại; báo theo từng encoding (Median được dự đoán khác Zero/NaN, mục 10).

### 7.3 Mechanism metrics (RQ1b, descriptive)
- **Candidate-level induced flip rate:** trên toàn bộ candidate được DiCE Random đánh giá (log lại), tỉ lệ candidate OFF-only flip dưới `child` mà không flip dưới `off_mask`. (Mô tả "số lượng" shortcut.)
- **Chi phí shortcut:** trong các primary CF OFF-shortcut-dependent: trung vị giá trị child được bật, tỉ lệ child ≤ 15 phút, canonical L1 so với CF semantic-valid của cùng query. (Mô tả "chi phí" shortcut theo encoding.)
- Rule taxonomy: phân bố vi phạm theo group và theo K1/K2/K3; tỉ lệ do post-hoc sparsity.

## 8. Statistical analysis

- **Paired design:** mọi so sánh giữa encoding hoặc giữa generator dùng cùng query, cùng seed, cùng model.
- **CI:** cluster bootstrap 95% theo **participant (SEQN)**, B = 2000, percentile; resample participant, giữ mọi (seed, query) của participant đó. Không coi các dòng query×seed là độc lập.
- **Seed variability:** mean ± SD qua 5 seed và số seed cùng dấu (k/5) cho mọi effect chính.
- **Primary family (Holm, α = 0.05, p từ paired bootstrap / sign-flip permutation 10,000 lần theo participant):**
  - H1 (RQ1): `SDR_OFF(dice_random) > 0` — một test cho mỗi (classifier × encoding) trên J → 6 test.
  - H2 (RQ2): `ΔSVC = SVC(sk_dice) − SVC(dice_random)` tại `B = 1600` — 6 test trên J.
  Tổng 12 test, Holm trên cả family.
- **Secondary (descriptive, chỉ effect size + CI, không p-value):** `SDR_OFF(dice_genetic)`, ON/DOM SDR, `sk_dice − dice_filter`, `sk_dice − geco`, encoding contrasts (median − zero, nan − zero), budget curves, ablation, replication I, kNN.
- **Band diễn giải cho so sánh RQ2 không đòi superiority:** `δ = 0.05` (điểm phần trăm SVC/coverage). "Tương đương thực tế" nếu CI 95% của Δ nằm trong `[−δ, +δ]`; "hơn/kém" nếu CI loại 0 **và** |Δ̂| ≥ δ; còn lại "không kết luận". δ là ngưỡng diễn giải mô tả, chọn trước, **không** phải margin lâm sàng.
- Không p-hack: không thêm/bớt seed, query, encoding sau khi xem kết quả; không chọn seed có lợi.

## 9. Gates

Tóm tắt; tiêu chí chi tiết ở `03_gate_acceptance_criteria.md`.

| Gate | Task | Deliverable | Ngày (ước lượng) |
|---|---|---|---|
| G0 | Literature audit, freeze protocol | PR này được duyệt, tag `protocol-v1.0` | D1 |
| G1 | Data preparation + knowledge extraction (PAQ, SMQ) cả hai cycles | processed data, rule registry đã xác nhận, cohort report, tests | D2–D3 |
| G2 | Standard DiCE benchmark + **G2a GeCo feasibility** | baseline results J; GeCo GO/fallback | D4–D5 |
| G3 | Semantic shortcut identification (OFF/ON/DOM, encoding, kNN) | mechanism analysis J | D6 |
| G4 | SK-DiCE implementation | generator + tests | D7 |
| G5 | Comparative evaluation + ablation + budget curves (J) | RQ2 results | D8–D9 |
| G6 | Cross-cycle replication (I) | replication results | D10 |
| G7 | Manuscript | short paper | D11–D12 |

## 10. Diễn giải kết quả (freeze cả positive và negative)

### 10.1 RQ1 — shortcut tồn tại?
| Kết quả G3 (J) | Diễn giải đã freeze | Hệ quả cho paper |
|---|---|---|
| **Strong**: `SDR_OFF(dice_random)` cận dưới CI > 0.10 ở 6/6 cell | Standard CF khai thác có hệ thống structural missingness | Giữ title và framing; RQ1 là kết quả chính |
| **Narrowed**: cận dưới CI > 0.05 ở ≥ 4/6 cell, ở ít nhất một standard generator | Shortcut có thật nhưng phụ thuộc generator/encoding | Framing "phụ thuộc search strategy × representation" (contribution 2 nặng hơn) |
| **Negative**: không đạt mức trên | Standard DiCE hiếm khi khai thác shortcut trên cohort này | **HOLD** framing hiện tại. Chuyển trọng tâm: (a) semantic violations mà không phụ thuộc shortcut ("vô hại nhưng mâu thuẫn"), (b) vai trò encoding; báo cáo negative result trung thực. Không đổi thiết kế để "tìm lại" shortcut |

Dự kiến (từ exploratory evidence, **không phải tiêu chí**): DiCE Random cao (repo cũ 44–65% CF), DiCE Genetic thấp (2–6%) do KD-tree init trên manifold. Nếu Genetic thấp, đó là **finding về search strategy**, không phải thất bại.

### 10.2 RQ1b — representation
- Nếu Median/NaN có chi phí shortcut thấp hơn Zero (child được bật nhỏ hơn, L1 nhỏ hơn) nhưng không nhiều shortcut hơn ở mức candidate → "representation quyết định **chi phí** của shortcut" (khớp exploratory).
- Nếu khác biệt encoding biến mất dưới DiCE → "thứ hạng encoding phụ thuộc generator"; không claim encoding nào tốt nhất.
- Với Median: factual N/A được encode thành `m_g`, trùng với một người hoạt động `m_g` phút trong encoded space. Nếu cơ chế shortcut dưới Median khác Zero/NaN (vd. CF đặt child = giá trị gần `m_g`), báo như phát hiện riêng về representation.
- ON-shortcut dưới Zero: **not identifiable** (P3), không báo là 0.

### 10.3 RQ1c — kNN
| Kết quả | Diễn giải đã freeze |
|---|---|
| **kNN detects** | Shortcut CF là off-manifold và plausibility tổng quát bắt được. Claim thu hẹp: codebook diagnostics **giải thích cơ chế cụ thể** (rule nào, group nào, OFF hay ON, và validity có phụ thuộc vào vi phạm hay không) mà kNN chỉ cho một điểm số vô hướng. Không claim "kNN thất bại" |
| **kNN does not detect** | Bằng chứng rằng shortcut do structural missingness là một failure mode **có cấu trúc** mà plausibility tổng quát bỏ sót; đánh giá giá trị bổ sung của codebook diagnostics bằng Recall, FPR, và số shortcut CF chỉ codebook phát hiện. Đây là bằng chứng mạnh nhất cho novelty, nhưng vẫn phải trình bày như trường hợp riêng của off-manifold / adversarial CF (Pawelczyk et al.) |
| **Partial** | Báo theo encoding; dự kiến Zero khó phát hiện hơn (p=0, minutes=10 gần p=0, minutes=0 trong encoded space). Claim theo từng representation |

### 10.4 RQ2 — mitigation
| Kết quả | Diễn giải đã freeze |
|---|---|
| SK-DiCE ≈ Filtering ≈ GeCo (trong band δ) | **Finding:** failure mode dễ khắc phục khi đã biết structural knowledge; vấn đề nằm ở chỗ standard CF không dùng knowledge đó. Vẫn là kết quả hợp lệ cho RQ2 |
| SK-DiCE > Filtering tại B nhỏ, ≈ tại B lớn | Lợi ích là **hiệu quả budget** (không lãng phí candidate), không phải chất lượng. Báo đúng như vậy |
| SK-DiCE < Filtering hoặc < GeCo | Báo trung thực; RQ1 không bị ảnh hưởng. Thảo luận nguyên nhân (vd. miền lấy mẫu uniform so với active domain của GeCo) |
| SK-DiCE tăng proximity / giảm coverage có ý nghĩa | Báo trade-off; không claim "preserves coverage" nếu CI của ΔCoverage vượt −δ |
| GeCo infeasible | Báo lý do kỹ thuật; dùng "GeCo-style group sampling"; giới hạn claim prior-art comparison |

### 10.5 G6 — replication
- **Replicated:** cùng chiều và tiêu chí G3 (strong hoặc narrowed) đạt trên I.
- **Partial:** cùng chiều nhưng không đạt ngưỡng → báo "directionally consistent", thu hẹp claim generalization.
- **Not replicated:** báo; claim chỉ giới hạn ở J; thảo luận khác biệt instrument/cohort giữa cycles. Không pool, không chọn cycle có lợi.

## 11. Exploratory evidence từ `clinical-cf-semantics` (không phải confirmatory)

Nguồn: `reports/01`–`08` trong repo `danh-tc/clinical-cf-semantics` (2026-12-12), chỉ J, 4–5 encodings, custom random search + DiCE 0.12.

| Finding exploratory | Số liệu | Vai trò trong protocol mới |
|---|---|---|
| Shortcut OFF tồn tại ở mọi encoding (custom search) | 96–100% CF vi phạm OFF mất validity khi che child | Động lực cho H1; tái kiểm định bằng DiCE |
| DiCE Random khai thác shortcut | 44–65% CF found là OFF-dependent; off_mask OFF-only: 88–90% mất validity | Kỳ vọng H1 dương với `dice_random` |
| DiCE Genetic ít khai thác | 2–6%; gắn với KD-tree init, không phải bug mutation | Kỳ vọng thấp; finding về search strategy |
| ON-shortcut tồn tại nhưng n nhỏ | ON-only: 7–62% mất validity dưới on_literal, n = 13–137 | Báo với CI; có thể không đủ power |
| Encoding quyết định chi phí shortcut | Median/NaN: trung vị 10 phút; Zero: 30 phút (custom search) | RQ1b |
| Thứ hạng encoding phụ thuộc generator | Hiệu ứng encoding lớn với custom search, mất với DiCE Random | Không giả định encoding nào tệ nhất |
| Guided ≈ filtering khi cùng số lượt predict | Lợi thế guided chỉ ở B nhỏ (+7–16 điểm SVC ở B = 100) | Lý do không đặt điều kiện superiority |
| Masking không sửa được CF | off_mask DiCE Random còn 18–40% CF vi phạm (vô hại về dự đoán) | Phân biệt "violation" và "shortcut" trong metrics |

Khác biệt chính so với repo cũ: (1) DiCE là generator chính, bỏ custom random search; (2) 3 encodings (bỏ sentinel ≡ zero với tree model, và median+flag); (3) thêm SMQ (nếu G1 xác nhận); (4) thêm GeCo, kNN, budget control bằng counting wrapper; (5) replication trên I; (6) SK-DiCE sinh child từ codebook domain, không dùng repair heuristic (days = 1, minutes = 10).

## 12. Change control

- Sau tag `protocol-v1.0`, mọi thay đổi ghi vào `protocol/DEVIATIONS.md`: ngày, mục bị đổi, lý do, **trước hay sau khi xem kết quả liên quan**, ảnh hưởng tới claim.
- Thay đổi sau khi xem kết quả chỉ được báo như exploratory/post-hoc trong paper.
- Bug fix không đổi định nghĩa (vd. lỗi off-by-one) ghi deviation nhưng không cần duyệt lại; thay đổi định nghĩa metric, cohort, label, threshold, gate criteria cần tác giả duyệt.
- Các config chạy thật phải load từ `configs/protocol_v1.yaml`; mỗi run lưu config snapshot, versions, git hash, data hash, query IDs.

## 13. Phê duyệt

| | |
|---|---|
| Protocol version | v1.0-rc1 |
| Tác giả duyệt | _(chờ)_ |
| Ngày freeze | _(chờ)_ |
| Commit hash / tag | _(chờ)_ |

### Các điểm cần tác giả xác nhận trước khi freeze (đã có giá trị mặc định trong protocol)
1. **Biểu diễn SMQ:** `SMK_NOW` nhị phân (every day / some days → 1; not at all → 0) thay vì SMQ040 3 mức. Mặc định: nhị phân (02 §4.3).
2. **SMQ020 là immutable** trong CF (lịch sử hút ≥100 điếu không thể đảo ngược). Mặc định: immutable.
3. **Phụ nữ mang thai:** repo cũ không loại. Mặc định: **giữ như repo cũ** (không loại) để nhất quán với exploratory evidence; báo số RIDEXPRG = 1 trong cohort và chạy sensitivity loại họ ở G5 (một cấu hình, J).
4. **Ngưỡng kNN** (§7.2) và **band δ = 0.05** (§8): mặc định như trên.
