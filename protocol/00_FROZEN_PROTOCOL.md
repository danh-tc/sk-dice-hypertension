# Frozen Research Protocol — `sk-dice-hypertension`

**Trạng thái:** `v1.0` — **FROZEN** (tag `protocol-v1.0`, 2026-12-15). Mọi thay đổi từ đây phải qua `protocol/DEVIATIONS.md` (mục 12).
Review: rc1 CONDITIONAL GO → rc2 CONDITIONAL GO (final review) → v1.0 sau khi sửa 4 điểm của final review (mục 14).

**Bản chất của protocol (nói rõ để tránh hiểu lầm):** đây là một **prospectively frozen replication protocol được định hướng bởi các thí nghiệm exploratory trước đó** (`clinical-cf-semantics`, mục 11), **không phải** một preregistration hoàn toàn độc lập. Thiết kế, ngưỡng và kỳ vọng đã được chọn khi tác giả **đã biết** kết quả exploratory trên NHANES 2017–2018. Vì vậy: (i) kết quả trên J là **confirmatory theo nghĩa replication với protocol đóng băng trước khi chạy** (pipeline mới, generator chính khác, model và query mới), không phải bằng chứng "mù"; (ii) NHANES 2015–2016 (I) chưa từng được dùng trong exploratory, nên G6 là kiểm định **độc lập nhất** trong nghiên cứu; (iii) paper phải ghi rõ điều này trong Methods và Limitations.

**Target:** RAIDS 2027 — Short Paper.

**Tên paper (đã chốt):** *Semantic Shortcuts in Clinical Counterfactual Explanations: A Knowledge-Guided Study of Structural Missingness*

**Bộ tài liệu protocol (đồng bộ v1.0)**

| File | Nội dung |
|---|---|
| `AGENTS.md` | Workflow, research principles, gate control cho agent / người thực hiện |
| `protocol/00_FROZEN_PROTOCOL.md` | (file này) scope, RQ, định nghĩa hình thức, thiết kế, metrics, thống kê, diễn giải |
| `protocol/01_literature_matrix.md` | Xác minh thư mục, literature comparison matrix theo RQ, reference tối thiểu |
| `protocol/02_dataset_knowledge_audit.md` | Audit PAQ/SMQ/ALQ, nhóm bổ sung, label, exclusion, leakage |
| `protocol/03_gate_acceptance_criteria.md` | GO/HOLD cho G0–G7, kể cả GeCo feasibility |
| `protocol/04_compute_estimate.md` | Tài nguyên tính toán và timeline 12 ngày |
| `configs/protocol_v1.yaml` | Cấu hình thực nghiệm (nguồn chân lý cho code) |
| `configs/rule_registry_v1.csv` | Rule registry K1–K3 |

---

## 1. Research scope

| Hạng mục | Quyết định |
|---|---|
| Main contribution | **Semantic Shortcut Identification and Mechanism Analysis** (RQ1) |
| Secondary contribution | **Knowledge-guided mitigation** (RQ2), trình bày như công cụ kiểm chứng cơ chế, không phải method mới |
| Không claim | algorithm novelty; việc dùng domain knowledge / logical constraints / feature grouping (prior art: GeCo, Asael et al.); "first" hay "chưa ai nghiên cứu" |
| Không mở rộng | Không thêm RQ, classifier, dataset hay method ngoài các mục trong protocol này |
| Task | Screening phân loại huyết áp đo được cao (mục 4.3). Không phải chẩn đoán, không phải khuyến nghị điều trị |
| "Semantic validity" | **Record consistency** theo skip pattern của CDC codebook. Không phải clinical feasibility hay actionability |
| `clinical-cf-semantics` | Chỉ là **exploratory evidence** (mục 11). Không tái sử dụng output, model hay query. Code có thể port nhưng phải qua test lại |

## 2. Research Questions (đã chốt)

- **RQ1 — Problem identification & mechanism.** *To what extent do counterfactual explanations exploit structural missingness-induced semantic shortcuts?*
  - RQ1a: Tỉ lệ CF prediction-valid mà validity **phụ thuộc** vào trạng thái mâu thuẫn (OFF và ON), theo generator × encoding × classifier.
  - RQ1b: Vai trò của **data representation** (Zero / Median / Native NaN) và **search strategy** (DiCE Random / Genetic) đối với tần suất và chi phí của shortcut.
  - RQ1c: Plausibility metric tổng quát (kNN distance) có phát hiện được shortcut không; codebook-based diagnostics bổ sung gì.
- **RQ2 — Mitigation.** *How effectively can knowledge-guided counterfactual generation mitigate semantic shortcuts under comparable search budgets?*
  - So sánh SK-DiCE với Standard DiCE, DiCE + Filtering, GeCo trên cùng model, cùng query, cùng trần model evaluations, và (với các generator dựa trên DiCE) **cùng search domain** (mục 6.3). Không có điều kiện SK-DiCE phải vượt GeCo hay Filtering.

## 3. Định nghĩa hình thức

### 3.1 Canonical space, dependency groups và activation

Mỗi bản ghi là `x = (x_imm, x_free, (G_g)_{g∈G})` trong **canonical semantic space** (không phải encoded space):

- `x_imm`: feature bất biến trong CF (RIDAGEYR, RIAGENDR, SMQ020).
- `x_free`: feature không có dependency (BMXBMI, PAD680).
- **Dependency group** `G_g` là một cây nhỏ gồm root/parent và các child; mỗi child `c` có **tập ancestor** `anc(c)` và **điều kiện activation** `act(c)`.
- Child có miền `D_c ∪ {⊥}`, `⊥` = **structural N/A** (skip pattern; khác ordinary missing, refused, don't know).

**Activation (đệ quy theo chuỗi lồng):**
`a_c(x) = act(c)(x) ∧ ∧_{c' ∈ anc(c), c' là child} a_{c'}(x)` — child chỉ được hỏi khi điều kiện của chính nó **và** của mọi ancestor đều thoả.

| Group | Node | `act` | Miền `D` |
|---|---|---|---|
| PAQ g ∈ {VIG_WORK, MOD_WORK, TRANSPORT, VIG_REC, MOD_REC} | parent `p_g ∈ {0,1}` | — | {0,1} |
| | `days_g` | `p_g = 1` | {1,…,7} |
| | `minutes_g` | `p_g = 1` | {10,…,1439} |
| SMOKING (điều kiện G1, 02 §4) | root `SMQ020 ∈ {0,1}` (immutable) | — | {0,1} |
| | `SMK_STATUS` | `SMQ020 = 1` | {1 = former, 2 = current} |
| | `SMD650` | `SMK_STATUS = 2` (và ancestor `SMK_STATUS` active) | {1,…,95} |

**Quy ước lưu trữ:** `⊥` được lưu bằng sentinel `0` cho **mọi** child (numeric và categorical). `0 ∉ D_c` với mọi child, nên canonical representation **không nhập nhằng**: `SMK_STATUS = 0` chỉ có nghĩa N/A; former smoker là `1`, current smoker là `2`.

### 3.2 Knowledge rules (K1–K3) và tập hợp lệ

Với mọi child `c` (rule ID đầy đủ ở `configs/rule_registry_v1.csv`):

- **K1 — OFF consistency:** `¬a_c(x) ⇒ c = ⊥`.
- **K2 — ON consistency:** `a_c(x) ⇒ c ≠ ⊥`.
- **K3 — Value consistency:** `a_c(x) ⇒ c ∈ D_c` (domain theo codebook hard edit; 02 §3.3).

Tập trạng thái hợp lệ: `V = {x : x thoả mọi K1–K3 và domain rule của x_free}`.

Phân loại candidate `x'`:
- `OFF-inc(x')`: ∃c: `¬a_c(x') ∧ c ≠ ⊥` (vi phạm K1).
- `ON-inc(x')`: ∃c: `a_c(x') ∧ c = ⊥` (vi phạm K2).
- `DOM-inc(x')`: ∃c: `a_c(x') ∧ c ∉ D_c ∪ {⊥}` (vi phạm K3).
- Loại: `consistent`, `OFF-only`, `ON-only`, `DOM-only`, `mixed`.

Ví dụ SMOKING: never-smoker (`SMQ020 = 0`) với CF `SMK_STATUS = 2, SMD650 = 10` vi phạm K1 ở cả `SMK_STATUS` và `SMD650` (SMD650 không active vì ancestor `SMK_STATUS` không active). Former smoker (`SMK_STATUS = 1`) với `SMD650 = 10` vi phạm K1 ở `SMD650`. Current smoker với `SMD650 = ⊥` vi phạm K2. Ever-smoker với `SMK_STATUS = ⊥` (vi phạm K2 ở `SMK_STATUS`) và `SMD650 = 10` còn vi phạm K1 ở `SMD650`, vì `a(SMD650) = [SMQ020 = 1 ∧ SMK_STATUS = 2]` sai khi ancestor ở N/A (descendant inactive) → `mixed`. Registry dùng rule riêng cho từng child: `K1/K2/K3_STATUS`, `K1/K2/K3_SMD650`.

### 3.3 Representation (encoder) và N/A identification

Encoding `r ∈ {zero, median, nan}` định nghĩa giá trị model-input `φ_r(⊥)` cho child:

| Child | Model input | `zero` | `median` | `nan` |
|---|---|---|---|---|
| numeric (days, minutes, SMD650) | 1 cột | `0` | median của giá trị hợp lệ (≠⊥) trên **train** | `NaN` |
| categorical `SMK_STATUS` | 2 cột one-hot `SMK_FORMER, SMK_CURRENT` | `(0,0)` | one-hot của **mode** hợp lệ trên train | `(NaN, NaN)` |

- Parent/root được encode nguyên (0/1). Median không kèm indicator flag.
- Canonical luôn không nhập nhằng. Ambiguity chỉ có thể xuất hiện **trong encoded space** và đó là **tính chất của encoding đang được nghiên cứu** (RQ1b), không phải lỗi biểu diễn: vd. `median` của minutes (factual N/A ≡ người hoạt động `m_g` phút) hoặc `median` của `SMK_STATUS` (N/A ≡ mode, vd. former). Với `zero`, `SMK_STATUS = ⊥ → (0,0)` khác cả former `(1,0)` và current `(0,1)`.

Encoder là hàm `E_r^ν(x)` phụ thuộc vào **quy tắc nhận diện N/A** `ν`. Với mỗi child `c`:

| ν | `c` được encode thành `φ_r(⊥)` khi | Ngược lại | Vai trò |
|---|---|---|---|
| `child` | `c = ⊥` | giá trị `c` | **Pipeline chuẩn**: train và sinh CF |
| `off_mask` | `c = ⊥ ∨ ¬a_c(x)` | giá trị `c` | Diagnostic: **chỉ** thay đổi child OFF-inc (che child khi nó không active) |
| `on_literal` | `c = ⊥ ∧ ¬a_c(x)` | giá trị `c`, với `c = ⊥` được truyền như **literal** `λ` | Diagnostic: **chỉ** thay đổi child ON-inc |

Literal `λ`: numeric → `0`; categorical → one-hot toàn `0`.

Tính chất bắt buộc (unit test ở G1/G4, kể cả **enumeration toàn bộ 18 trạng thái** `SMQ020 × SMK_STATUS × SMD650 ∈ {⊥, hợp lệ, ngoài miền}` cho mỗi encoding × ν):
- **P1:** `∀x ∈ V: E_r^child(x) = E_r^off_mask(x) = E_r^on_literal(x)`. Factual predictions, train data và model **không đổi** giữa các ν.
- **P2:** `off_mask` khác `child` chỉ ở child OFF-inc; `on_literal` khác `child` chỉ ở child ON-inc.
- **P3:** với `zero`, `φ(⊥) = λ`, nên `on_literal ≡ child`: **ON-shortcut không xác định được dưới Zero** (báo "not identifiable", không phải "= 0").
- **P4:** shortcut dưới Median định nghĩa được vì N/A được xác định trong **canonical space** bằng codebook.
- Nếu P1–P3 cho SMOKING không đạt được trong G1 → **fallback PAQ-only** (03 §G1, S6).

Model `f_r` được train trên `E_r^child(X_train)`, **không retrain** trong mọi diagnostic. `ŷ(x; ν) = 1[f_r(E_r^ν(x)) ≥ 0.5]`.

### 3.4 Counterfactual, validity và semantic shortcut

Factual query `x` có `ŷ(x; child) = 1` (high-risk); desired class `y* = 0`. CF primary của một query × generator: CF prediction-valid có canonical distance nhỏ nhất trong **output đã xác minh** của generator (mục 6.1); tie-break theo thứ tự trả về.

- **Prediction-valid:** `ŷ(x'; child) = y*`.
- **Semantic-valid:** prediction-valid **và** `x' ∈ V`.
- **OFF-shortcut-dependent:** prediction-valid, `OFF-inc(x')`, và `ŷ(x'; off_mask) ≠ y*`.
- **ON-shortcut-dependent:** prediction-valid, `ON-inc(x')`, và `ŷ(x'; on_literal) ≠ y*` (chỉ `median`, `nan`).
- **DOM-shortcut-dependent (secondary):** prediction-valid, `DOM-inc(x')`, và `ŷ(clip_D(x'); child) ≠ y*` (`clip_D` chiếu từng child active về điểm gần nhất trong `D_c`).
- **Semantic shortcut:** CF prediction-valid nhưng mất validity khi **chỉ** ảnh hưởng của trạng thái mâu thuẫn bị vô hiệu hoá bằng intervention tương ứng, trên **cùng** classifier.

Diễn giải được phép: "validity phụ thuộc vào cách encoder biểu diễn trạng thái mâu thuẫn". **Không** diễn giải thành "mọi cách sửa hợp lệ đều thất bại" hay quan hệ nhân quả lâm sàng. Diagnostic intervention chỉ dùng để phân tích cơ chế; không phải generator đề xuất.

### 3.5 Distance và sparsity

- **Proximity (primary):** range-normalized L1 trong canonical space trên feature mutable; range từ train. Child numeric: `⊥` có toạ độ 0, bật child từ ⊥ lên `v` tốn `v / range`. Categorical `SMK_STATUS`: thay đổi giá trị (kể cả ⊥ ↔ giá trị) tốn 1.
- **Proximity (sensitivity):** group-aware distance (đổi trạng thái activation tốn 1; thay đổi trong cùng trạng thái active tốn `|Δ|/range`).
- **Sparsity:** số **action group** thay đổi (BMI, PAD680, mỗi group PAQ, SMOKING).
- **kNN plausibility:** mục 7.3.

## 4. Data

Chi tiết ở `02_dataset_knowledge_audit.md`.

### 4.1 Cycles
- NHANES 2017–2018 (J): development và evaluation chính.
- NHANES 2015–2016 (I): **independent cycle replication**; pipeline giống hệt, model train lại trên I, **không pool**, không transfer model.

### 4.2 Files
DEMO, BPX (auscultatory), BMX, PAQ, SMQ cho mỗi cycle. Không dùng BPXO, BPQ, RXQ, ALQ. Ghi SHA256; không tải tự động; không ghi đè raw.

### 4.3 Label (giữ nguyên từ repo cũ)
`y = 1` nếu mean(BPXSY1–4) ≥ 140 **hoặc** mean(BPXDI1–4) ≥ 90 mmHg, mean trên các lần đo có giá trị. BPXDI = 0 coi là thiếu cho lần đo đó (sensitivity: giữ). Loại người không có SBP hoặc DBP hợp lệ. Nhãn là **measured high BP**: không tính thuốc (BPQ), không survey weights (limitations).

### 4.4 Cohort và exclusion
Tuổi ≥ 18; inner join theo SEQN; loại theo thứ tự ở 02 §6.2 và báo số dòng mỗi bước. **Giữ phụ nữ mang thai** (đã duyệt), báo số RIDEXPRG = 1, sensitivity loại họ ở G5. Không loại theo outcome hay kết quả model.

### 4.5 Features
Khi G1 xác nhận SMOKING: canonical 22 feature = RIDAGEYR, RIAGENDR, BMXBMI, PAD680, 15 biến PAQ, SMQ020, SMK_STATUS, SMD650 (model input 23 cột do one-hot `SMK_STATUS`). Nếu SMOKING bị HOLD: 19 feature PAQ-only.

### 4.6 Leakage prevention
- Cấm BPX*, BPXO*, BPQ*, RXQ*.
- Median, mode, range, kNN reference fit **chỉ trên train split**. Query chỉ từ test split.
- Không chọn feature, không tune dựa trên test hay kết quả CF.

## 5. Models

- Split stratified 70/30, seed ∈ {42,…,46}; seed điều khiển split, model và RNG generator.
- **RF:** `n_estimators=100, min_samples_leaf=5`. **XGB:** `n_estimators=120, max_depth=3, eval_metric=logloss`. Không tune.
- Threshold 0.5. Báo AUROC, AUPRC, accuracy, prevalence, n_train/n_test. Không claim AUROC tương đương giữa encodings.
- 2 cycle × 2 classifier × 3 encoding × 5 seed = **60 model**.

## 6. Counterfactual generators

Chung cho mọi generator: tìm kiếm trong canonical space; classifier bọc bởi `BudgetLedger(model, E_r^child, B)` (6.1); age, sex, SMQ020 không đổi; `total_CFs = 4`; seed RNG = `seed·10^6 + SEQN` (ghép cặp giữa encodings và giữa generator dùng chung sampler). CF được đánh giá **nguyên trạng** (không decode, không repair).

| ID | Tên | Mô tả | Vai trò |
|---|---|---|---|
| `dice_random` | Standard DiCE Random | dice-ml 0.12, `method="random"`, `sample_size=100`, post-hoc sparsity **mặc định** | Baseline 1 (RQ1 primary) |
| `dice_genetic` | Standard DiCE Genetic | dice-ml 0.12, `method="genetic"`, KD-tree init, mutation bản phát hành, post-hoc mặc định | Baseline 2 (RQ1) |
| `dice_random_m` | Standard DiCE Random, matched | như `dice_random` nhưng dùng **matched search configuration** (6.3) | Reference cho RQ2 |
| `dice_filter` | DiCE + Semantic Filtering | matched configuration; candidate `∉ V` bị loại **trước** model call (không tốn evaluation) | Constrained control |
| `sk_dice` | SK-DiCE | matched configuration; candidate từ sampler chuẩn rồi qua **knowledge map** `T` (6.3) trước model call | Proposed (mechanism verification tool) |
| `geco` | GeCo | GeCo.jl `7b8c430`; mỗi dependency group là `@GROUP`, K1–K3 bằng `@PLAF`; classifier là Julia `Function` gọi `BudgetLedger` | Constrained baseline (prior art) |
| `post_filter` | Standard DiCE, lọc sau | lọc output của `dice_random` theo V sau khi sinh | Descriptive only |

Ghi chú:
- **DiCE Genetic 0.12 có bug mutation** (`uniform(lo, lo)`; PR #472 chưa merge tại 2026-12-12). Primary dùng bản phát hành nguyên trạng; sensitivity: bản vá trên J. Không sửa DiCE thêm.
- **Ablation SK-DiCE (J):** `sk_dice_k1` (T chỉ áp K1), `sk_dice_k12` (K1+K2), `sk_dice` (K1–K3).
- **GeCo:** feasibility check G2a (timebox 1 ngày) trước full run. Fallback đã freeze: (1) GeCo.jl gốc + Manifest gốc; (2) GeCo.jl gốc + dependency cập nhật tối thiểu, **không sửa `src/components`**; (3) nếu thất bại trong timebox: báo *GeCo infeasible* với lý do, chạy **"GeCo-style group sampling"** (copy nguyên group từ một dòng train), không gọi là GeCo.
- GeCo dùng **active domain của dữ liệu** làm search domain (khác DiCE). So sánh với GeCo vì vậy chỉ là descriptive (không thuộc primary family) và phải ghi rõ khác biệt domain.

### 6.1 Budget accounting (formal)

**Ledger.** Mỗi query × generator có một `BudgetLedger` với trần `B` và các thành phần:
- `used` — số dòng đã thực sự đưa vào `predict_proba` (model evaluations).
- `log` — danh sách `(x_i, p_i, t_i)` cho **mọi** dòng đã được evaluate: canonical state, xác suất, thứ tự.
- `exhausted` — cờ khi `used = B`.

**Quy tắc evaluate một batch `X` (n dòng), `r = B − used`:**
1. Nếu generator là `dice_filter`: các dòng `∉ V` nhận `p = 1.0` (lớp factual, tức không đạt desired class) **mà không gọi model**, không tính vào `used`, không ghi vào `log` như dòng đã evaluate (ghi riêng `rejected`).
2. `k = min(n_eval, r)` dòng đầu (theo thứ tự batch) được evaluate thật; `used += k`; ghi vào `log`.
3. Các dòng còn lại **không** được evaluate: trả về `p = 1.0` (không đạt desired class), đánh dấu `unevaluated`, đặt `exhausted = True`.
4. Ledger **không bao giờ raise exception** để ngắt generator. Generator tiếp tục tới điều kiện dừng của chính nó; mọi lời gọi sau khi cạn budget đều trả về `p = 1.0` mà không gọi model.

**Output đã xác minh.** CF mà generator trả về chỉ được tính nếu canonical state của nó **có trong `log`** với `p_i < 0.5` (đã evaluate trong budget và đạt desired class). CF không có trong `log` (vd. tạo bởi post-hoc sparsity sau khi cạn budget) bị loại và đếm vào `unverified_outputs`.

**Best-so-far (incumbent).** Không giả định generator tự giữ incumbent khi bị cắt. Harness tính độc lập:
`incumbent(B) = argmin_{(x_i,p_i) ∈ log, p_i < 0.5} L1(x, x_i)` (tie → `t_i` nhỏ nhất); `semantic incumbent` = như trên nhưng thêm `x_i ∈ V`.

**Hai output được báo cáo:**
- **Generator output (primary):** primary CF chọn trong output đã xác minh (3.4). Đây là hành vi của generator.
- **Ledger incumbent (secondary, budget analysis):** `incumbent(B)` và `semantic incumbent(B)`. Dùng thống nhất cho mọi generator (kể cả GeCo) để vẽ budget curves; không phụ thuộc cách generator xử lý việc bị cắt.

**Chi phí khác (không tính vào `used`, báo riêng):**
- **Setup:** dự đoán phục vụ khởi tạo không theo query (DiCE Genetic dựng KD-tree từ train; GeCo precompute domain).
- **Evaluation-time:** dự đoán lại CF dưới `off_mask`, `on_literal`, `clip`, và kiểm tra lại output — thuộc phân tích, không thuộc search.

**Trần:** primary `B = 1600`. Budget curves `B ∈ {100, 400, 1600}` (J; `dice_random_m`, `dice_filter`, `sk_dice`, `geco`) chạy **riêng** cho từng B (generator có thể thích nghi theo cấu hình); cấu hình (`sample_size`, số vòng, population, iterations, GeCo `max_num_generations`) chọn sao cho trần cấu hình ≥ B, ledger áp trần thật. Báo `used`, `exhausted`, `unverified_outputs` cho mọi run.

Unit test bắt buộc (G2): đếm đúng; cắt đúng ở B; dòng bị filter không đếm; không exception; incumbent khớp tính tay trên log tổng hợp.

### 6.2 Query set
- Query = participant trong test split có `ŷ = 1` dưới **cả ba** encoding của cùng (cycle, classifier, seed). Tối đa 200 / (cycle, classifier, seed), lấy mẫu với RNG cố định theo seed, **trước** khi chạy generator. Lưu query IDs.
- Giữ mọi query, kể cả no-CF. Báo số positive theo từng model (model-specific cohort) như mô tả.

### 6.3 Matched search domain (DiCE Random, Filtering, SK-DiCE)

Mục tiêu: hiệu khác giữa `dice_random_m`, `dice_filter`, `sk_dice` chỉ đến từ **cách dùng knowledge**, không từ sampling distribution, feature range hay post-hoc processing.

**Matched search configuration (chung cho ba generator):**
- Cùng `features_to_vary`, cùng immutables, cùng **feature range** (min/max của train, mỗi feature; categorical: tập giá trị quan sát trên train, kể cả ⊥).
- Cùng **base sampler** `Q`: sampler của DiCE Random 0.12 (chọn tập feature thay đổi và giá trị theo đúng thủ tục của DiCE), cùng RNG stream cho cùng query (seed giống nhau ⇒ cùng chuỗi candidate thô).
- **Post-hoc sparsity tắt** (`posthoc_sparsity_param=None`) cho cả ba, vì post-hoc theo từng feature có thể tạo vi phạm mới và là một bước xử lý khác nhau giữa generator. Hiệu ứng của post-hoc mặc định được đo riêng bằng `dice_random` vs `dice_random_m`.
- Cùng `total_CFs`, cùng tiêu chí chọn primary CF, cùng B.

**Ba cách dùng knowledge trên cùng candidate thô `x̃ ~ Q`:**
- `dice_random_m`: evaluate `x̃` (không knowledge).
- `dice_filter`: evaluate `x̃` nếu `x̃ ∈ V`, ngược lại loại (knowledge như **acceptance test**; phân phối được evaluate là `Q | V`).
- `sk_dice`: evaluate `T(x̃)` (knowledge như **constructor**; phân phối được evaluate là `T#Q`), trong đó **knowledge map** `T` xử lý từng child theo thứ tự cha → con:
  1. Nếu `¬a_c`: đặt `c = ⊥` (K1).
  2. Nếu `a_c` và `c = ⊥` hoặc `c ∉ D_c`: **lấy mẫu lại** `c` từ `Q` restricted vào `D_c ∩ range_c` (K2, K3), dùng RNG stream riêng của query.
  3. Ngược lại giữ `c`.
  Parent, root, `x_free` **không đổi** bởi T, nên phân phối biên của parent và của feature tự do giữa `sk_dice` và `dice_random_m` là **giống hệt**.

**Diagnostic bắt buộc (báo ở G5):** trên các candidate được evaluate của mỗi generator: tỉ lệ parent = 1 theo group, phân phối giá trị child (median, IQR), số group thay đổi / candidate, tỉ lệ candidate unique. Nếu `dice_filter` và `sk_dice` khác nhau ở các phân phối này, kết quả RQ2 được diễn giải là khác biệt **giữa hai cách dùng knowledge** (acceptance vs constructor) trên cùng base sampler, không phải khác biệt về range.

**Ablation tách từng rule:** `sk_dice_k1`, `sk_dice_k12` chỉ thay đổi bước 1–2 của T.

## 7. Evaluation metrics

### 7.1 Metric chính

Đơn vị: query × (cycle, classifier, encoding, generator, seed). Denominator luôn ghi rõ.

| Metric | Định nghĩa | Denominator | Hướng |
|---|---|---|---|
| Prediction coverage | query có ≥1 CF prediction-valid trong output đã xác minh | eligible queries | ↑ |
| **SVC-primary** | primary CF là semantic-valid | eligible queries | ↑ |
| **SVC-any** | có ≥1 CF semantic-valid trong output đã xác minh (≤ 4 CF) | eligible queries | ↑ |
| Semantic violation rate | primary CF `∉ V`; theo rule, theo loại OFF/ON/DOM | queries có primary CF | ↓ |
| Shortcut dependence rate (SDR) | primary CF là OFF- (ON-, DOM-) shortcut-dependent | queries có primary CF (**primary**); / primary CF vi phạm loại tương ứng (conditional) | ↓ |
| Proximity | canonical L1 của primary CF | paired co-successful queries | ↓ |
| Sparsity | số action group thay đổi của primary CF | như trên | ↓ |
| Model evaluations | `used`; setup và evaluation-time báo riêng | mọi query | ↓ |
| kNN plausibility | mục 7.3 | primary CF | ↓ |

- **SVC-primary** nhất quán với SDR và proximity (cùng một CF) và là endpoint cho RQ2. **SVC-any** báo song song; chênh `SVC-any − SVC-primary` cho biết generator có tìm được CF hợp lệ nhưng không chọn nó làm primary vì xa hơn.
- Null khi không có CF, không ép null thành false.
- **Violation rate = 0 không bao giờ là bằng chứng duy nhất cho superiority** (đúng theo thiết kế với `sk_dice`, `dice_filter`, `geco`).

### 7.2 Mechanism metrics (RQ1b, descriptive)
- **Candidate-level induced flip rate:** trên `log` của `dice_random` (J, B = 1600), tỉ lệ candidate OFF-only flip dưới `child` nhưng không dưới `off_mask` ("số lượng" shortcut).
- **Chi phí shortcut:** trong primary CF OFF-shortcut-dependent: trung vị giá trị child được bật, tỉ lệ minutes ≤ 15, canonical L1 so với CF semantic-valid gần nhất trong `log` của cùng query ("chi phí" shortcut).
- Rule taxonomy theo group và K1/K2/K3; tỉ lệ vi phạm do post-hoc sparsity (`dice_random` vs `dice_random_m`).

### 7.3 kNN plausibility (RQ1c)

**Distance family thống nhất giữa encodings:** Gower-type range-normalized L1 trong **encoded space** (knowledge-free):
`d(u, v) = (1/P) Σ_j δ_j(u_j, v_j)`, với `δ_j = |u_j − v_j| / range_j` nếu cả hai quan sát được; `δ_j = 1` nếu đúng một giá trị là NaN; `δ_j = 0` nếu cả hai NaN. `range_j` từ encoded train (bỏ NaN). Với `zero` và `median` (không có NaN) công thức trùng với range-normalized L1 thông thường; với `nan` đây là cùng family có quy tắc cho missing. Không dùng metric khác nhau cho từng encoding.

- `d_kNN(x')` = trung bình `d` tới `k = 5` láng giềng gần nhất trong **train split** (cả hai lớp).
- **Ngưỡng flag:** `τ_95` = phân vị 95 của `d_kNN` trên factual test rows của cùng cell.
- **Detection analysis:** trên primary CF prediction-valid của `dice_random` và `dice_genetic`: `AUROC_kNN` (điểm `d_kNN`, nhãn OFF-shortcut-dependent), CI bootstrap theo participant; `Recall@τ95`; `FPR@τ95` (trên CF semantic-valid); partial AUROC trong tertile canonical L1 để kiểm soát confound khoảng cách.
- **Tiêu chí (đã duyệt, freeze):**
  - **kNN detects:** `AUROC ≥ 0.80`, cận dưới CI ≥ 0.70, **và** `Recall@τ95 ≥ 0.50` ở ≥ 4/6 cell (classifier × encoding) của J.
  - **kNN does not detect:** `AUROC < 0.65` **hoặc** `Recall@τ95 < 0.20` ở ≥ 4/6 cell.
  - **Partial:** còn lại; báo theo encoding.
- **Sensitivity (bắt buộc, descriptive):** (i) mismatch penalty cho NaN `∈ {0.5, 1}`; (ii) `nan_euclidean` cho `nan` và Euclidean range-normalized cho `zero/median`; (iii) `k ∈ {1, 10}`; (iv) canonical-space group-aware distance (biết ⊥; chỉ để giải thích, không dùng cho quyết định).
- **Limitation ghi sẵn:** penalty mismatch NaN = 1 là lựa chọn quy ước; kết luận về `nan` phải kèm sensitivity (i)–(ii). Nếu kết luận đảo chiều giữa các sensitivity, phân loại cell đó là **Partial**.

## 8. Statistical analysis

- **Paired design:** so sánh giữa encoding hoặc generator dùng cùng query, cùng seed, cùng model.
- **CI:** cluster bootstrap 95% theo **participant (SEQN)**, B = 2000, percentile; resample participant, giữ mọi (seed, query) của participant đó.
- **Seed variability:** mean ± SD qua 5 seed và số seed cùng dấu (k/5).
- **Ưu tiên effect size và CI, không dựa vào null-hypothesis test cho contribution.**

### 8.1 Primary estimands
- **E1 (RQ1):** `SDR_OFF` của `dice_random` và `dice_genetic`, mỗi (classifier × encoding) trên J. So với **ngưỡng practical relevance `ρ = 0.10`** (≥ 10% CF prediction-valid phụ thuộc shortcut). Quyết định dựa trên **CI đồng thời** cho 6 cell của mỗi generator (Bonferroni, mức 1 − 0.05/6 ≈ 99.17%).
- **E2 (RQ2):** `ΔSVC-primary = SVC-primary(sk_dice) − SVC-primary(dice_random_m)` tại `B = 1600`, mỗi cell, với CI đồng thời như trên; diễn giải theo band δ.
- Báo kèm `ΔSVC-any`, `ΔCoverage`, `ΔProximity`.

### 8.2 Secondary (descriptive, effect size + CI 95%)
`SDR_ON`, `SDR_DOM`, `sk_dice − dice_filter`, `sk_dice − geco`, `dice_random − dice_random_m` (post-hoc), encoding contrasts (median − zero, nan − zero), budget curves, ablation, kNN, replication I. Permutation p-value (sign-flip theo participant, 10,000) chỉ để tham khảo trong supplementary, không dùng cho quyết định.

### 8.3 Band diễn giải
`δ = 0.05` (đã duyệt): "tương đương thực tế" nếu CI của Δ nằm trong `[−δ, +δ]`; "hơn/kém" nếu CI loại 0 **và** |Δ̂| ≥ δ; còn lại "không kết luận". δ là ngưỡng mô tả, chọn trước, **không** phải margin lâm sàng.

Không p-hack: không thêm/bớt seed, query, encoding sau khi xem kết quả; không chọn seed có lợi.

## 9. Gates

Chi tiết ở `03_gate_acceptance_criteria.md`; quy trình ở `AGENTS.md`.

| Gate | Task | Deliverable | Ngày |
|---|---|---|---|
| G0 | Literature audit, freeze protocol | rc2 được duyệt, tag `protocol-v1.0` | D1 |
| G1 | Data + knowledge extraction (PAQ, SMQ), hai cycles | processed data, rule registry đã xác nhận, cohort report, tests | D2–D3 |
| G2 | Standard DiCE benchmark + **G2a GeCo feasibility** | baseline J; GeCo GO/fallback | D4–D5 |
| G3 | Semantic shortcut identification (OFF/ON/DOM, encoding, kNN) | mechanism analysis J | D6 |
| G4 | SK-DiCE implementation | generator + tests | D7 |
| G5 | Comparative evaluation + ablation + budget curves (J) | RQ2 results | D8–D9 |
| G6 | Cross-cycle replication (I) | replication results | D10 |
| G7 | Manuscript | short paper | D11–D12 |

## 10. Diễn giải kết quả (freeze cả positive và negative)

### 10.1 RQ1 — shortcut tồn tại và có ý nghĩa thực tế?
| Kết quả G3 (J) | Diễn giải | Hệ quả |
|---|---|---|
| **Strong**: cận dưới CI đồng thời của `SDR_OFF(dice_random)` ≥ ρ = 0.10 ở 6/6 cell | Standard CF khai thác có hệ thống structural missingness ở mức có ý nghĩa thực tế | Giữ framing; RQ1 là kết quả chính |
| **Narrowed**: ước lượng điểm ≥ ρ **và** cận dưới CI đồng thời > 0.05 ở ≥ 4/6 cell, ở ít nhất một standard generator | Shortcut có thật nhưng phụ thuộc generator/encoding | Framing nhấn mạnh search strategy × representation |
| **Negative**: không đạt | Standard DiCE hiếm khi khai thác shortcut ở mức có ý nghĩa thực tế trên cohort này | **HOLD** framing. Báo negative result; tác giả chọn hướng (03 §G3). Không đổi thiết kế để tìm lại shortcut |

Kỳ vọng từ exploratory evidence (không phải tiêu chí): DiCE Random cao, DiCE Genetic thấp. Trong repo cũ, mức khai thác thấp của Genetic **đi kèm (association)** với KD-tree initialization (population khởi tạo từ dòng train thật); thí nghiệm random-init khi đó bị thoái hoá nên **chưa chứng minh** KD-tree init là nguyên nhân, càng không phải nguyên nhân duy nhất. Protocol này chỉ báo association; không có thí nghiệm nhân quả cho câu hỏi đó (ngoài scope). Nếu Genetic thấp, viết là "Genetic ít khai thác shortcut trong cấu hình mặc định", kèm limitation.

### 10.2 RQ1b — representation
- Median/NaN có chi phí shortcut thấp hơn Zero nhưng không nhiều shortcut hơn ở mức candidate → "representation quyết định **chi phí** của shortcut".
- Khác biệt encoding biến mất dưới DiCE → "thứ hạng encoding phụ thuộc generator"; không claim encoding nào tốt nhất.
- Median: factual N/A ≡ một giá trị hợp lệ trong encoded space (minutes = `m_g`; `SMK_STATUS` = mode). Nếu cơ chế shortcut dưới Median khác Zero/NaN, báo như phát hiện riêng về representation.
- ON-shortcut dưới Zero: **not identifiable** (P3).

### 10.3 RQ1c — kNN
| Kết quả | Diễn giải |
|---|---|
| **kNN detects** | Shortcut CF là off-manifold và plausibility tổng quát bắt được. Claim thu hẹp: codebook diagnostics **giải thích cơ chế cụ thể** (rule, group, OFF/ON, và validity có phụ thuộc vào vi phạm hay không) mà kNN chỉ cho một điểm số vô hướng |
| **kNN does not detect** | Shortcut do structural missingness là failure mode **có cấu trúc** mà plausibility tổng quát bỏ sót; đánh giá giá trị bổ sung của codebook diagnostics bằng Recall, FPR và số shortcut CF chỉ codebook phát hiện. Vẫn trình bày như trường hợp riêng của off-manifold / adversarial CF |
| **Partial** | Báo theo encoding và kèm sensitivity 7.3 |

### 10.4 RQ2 — mitigation
| Kết quả | Diễn giải |
|---|---|
| SK-DiCE ≈ Filtering ≈ GeCo (trong band δ) | **Finding:** failure mode dễ khắc phục khi đã biết structural knowledge; vấn đề là standard CF không dùng knowledge đó |
| SK-DiCE > Filtering ở B nhỏ, ≈ ở B lớn | Lợi ích là **hiệu quả budget** của knowledge-as-constructor so với knowledge-as-filter trên cùng base sampler |
| SK-DiCE < Filtering hoặc < GeCo | Báo trung thực; RQ1 không bị ảnh hưởng; thảo luận (vd. phân phối `T#Q` vs `Q|V`, active domain của GeCo) |
| SK-DiCE tăng proximity / giảm coverage | Báo trade-off; không claim "preserves coverage" nếu CI của ΔCoverage vượt −δ |
| GeCo infeasible | Báo lý do kỹ thuật; "GeCo-style group sampling"; thu hẹp claim prior-art comparison |

### 10.5 G6 — replication
- **Replicated:** tiêu chí G3 (Strong hoặc Narrowed) đạt trên I, cùng chiều.
- **Partial:** cùng chiều ở ≥ 4/6 cell nhưng không đạt ngưỡng CI → "directionally consistent".
- **Not replicated:** claim giới hạn ở J; thảo luận. Không pool, không chọn cycle có lợi.

## 11. Exploratory evidence từ `clinical-cf-semantics` (không phải confirmatory)

Protocol này được thiết kế **sau khi** biết các kết quả dưới đây; xem phần "Bản chất của protocol" ở đầu file.

Nguồn: `reports/01`–`08` (2026-12-12), chỉ J, custom random search + DiCE 0.12.

| Finding exploratory | Số liệu | Vai trò |
|---|---|---|
| Shortcut OFF tồn tại ở mọi encoding (custom search) | 96–100% CF vi phạm OFF mất validity khi che child | Động lực cho E1 |
| DiCE Random khai thác shortcut | 44–65% CF found là OFF-dependent | Kỳ vọng E1 cao với `dice_random` |
| DiCE Genetic ít khai thác | 2–6%; **đi kèm** KD-tree init, không do bug mutation; random-init thoái hoá nên chưa xác lập nhân quả | Kỳ vọng thấp; chỉ claim association |
| ON-shortcut tồn tại nhưng n nhỏ | ON-only: 7–62% mất validity, n = 13–137 | Báo với CI; có thể thiếu power |
| Encoding quyết định chi phí shortcut | Median/NaN: trung vị 10 phút; Zero: 30 phút (custom search) | RQ1b |
| Thứ hạng encoding phụ thuộc generator | Hiệu ứng lớn với custom search, mất với DiCE Random | Không giả định encoding nào tệ nhất |
| Guided ≈ filtering khi cùng số lượt predict | Lợi thế guided chỉ ở B nhỏ | Lý do không đặt điều kiện superiority |
| Masking không sửa được CF | off_mask DiCE Random còn 18–40% CF vi phạm | Phân biệt violation và shortcut |

Khác biệt so với repo cũ: DiCE là generator chính; 3 encodings; thêm SMOKING (nếu G1 đạt); GeCo, kNN, budget ledger; matched search domain; replication I; SK-DiCE dùng knowledge map với resampling từ cùng base sampler, không dùng repair heuristic (days = 1, minutes = 10).

## 12. Change control

- Sau tag `protocol-v1.0`, mọi thay đổi ghi vào `protocol/DEVIATIONS.md`: ngày, mục, lý do, **trước hay sau khi xem kết quả liên quan**, ảnh hưởng tới claim.
- Thay đổi sau khi xem kết quả chỉ được báo như exploratory/post-hoc.
- Bug fix không đổi định nghĩa: ghi deviation, không cần duyệt lại. Đổi định nghĩa metric, cohort, label, threshold, gate criteria: cần tác giả duyệt.
- Code load cấu hình từ `configs/protocol_v1.yaml`; mỗi run lưu config snapshot, versions, git hash, data hash, query IDs.

## 13. Phê duyệt

| | |
|---|---|
| Protocol version | v1.0 (frozen) |
| Review rc1 | 2026-12-15 — CONDITIONAL GO (Stephen) |
| Final review rc2 | 2026-12-15 — CONDITIONAL GO (Stephen); 4 điểm đã sửa (mục 14) |
| Ngày freeze | 2026-12-15 |
| Tag | `protocol-v1.0` (commit hash: xem `git rev-list -n 1 protocol-v1.0`; ghi trong `protocol/DEVIATIONS.md`) |

Quyết định đã được tác giả duyệt ở review rc1: SMQ020 immutable; giữ phụ nữ mang thai trong cohort, sensitivity loại họ; ngưỡng kNN (7.3); δ = 0.05. Biểu diễn SMOKING đổi sang `SMK_STATUS ∈ {0 = N/A, 1 = former, 2 = current}` theo yêu cầu review.

## 14. Changelog rc1 → rc2

| # | Yêu cầu review | Thay đổi | Vị trí |
|---|---|---|---|
| 1 | SMQ ambiguity | `SMK_NOW` → `SMK_STATUS ∈ {0=⊥, 1=former, 2=current}`; activation đệ quy; rules K1a/K1b/K2a/K2b/K3; encoder one-hot; diagnostics cho chuỗi lồng; test 18 trạng thái; fallback PAQ-only (S6) | §3.1–3.3; 02 §3.2, §4; registry; YAML; 03 §G1 |
| 2 | Hai loại SVC | SVC-primary (endpoint RQ2) và SVC-any | §7.1, §8.1 |
| 3 | Budget accounting | `BudgetLedger`: không exception, output đã xác minh, incumbent tính từ log | §6.1; 03 §G2 |
| 4 | Search domain | Matched configuration; knowledge-as-filter vs knowledge-as-constructor trên cùng base sampler; post-hoc tắt; `dice_random_m`; distribution diagnostics | §6, §6.3 |
| 5 | H1 | Bỏ test SDR > 0; ước lượng + CI đồng thời so với ρ = 0.10 | §8.1, §10.1; 03 §G3 |
| 6 | kNN distance | Một family Gower-type L1 cho mọi encoding; sensitivity; limitation | §7.3 |
| 7 | GeCo | Giữ timebox và fallback | §6; 03 §G2a |
| 8 | KD-tree | Chỉ association, không nhân quả | §10.1, §11 |
| 9 | Phê duyệt | Ghi nhận các quyết định đã duyệt | §13 |
| 10 | Đồng bộ + AGENTS.md | Mọi file lên rc2; thêm `AGENTS.md` | toàn bộ |

## 15. Changelog rc2 → v1.0 (final review)

| # | Yêu cầu | Thay đổi |
|---|---|---|
| 1 | YAML structure | Khôi phục `queries.frozen_before_generation: true`, `queries.desired_class: 0`, và section `generation` riêng (lỗi do chỉnh sửa rc2) |
| 2 | SMOKING registry vs recursive activation | Rule theo từng child (`K1/K2/K3_STATUS`, `K1/K2/K3_SMD650`); `K1_SMD650` bao gồm descendant inactive khi `SMK_STATUS = ⊥`; registry có cột `activation_expr` máy đọc được |
| 3 | Validation | `scripts/check_protocol.py`: parse YAML, kiểm tra completeness, đối chiếu registry với định nghĩa đệ quy trên toàn bộ trạng thái SMOKING và PAQ; kết quả ở `protocol/validation_v1.0.txt` |
| 4 | Framing | Mô tả là prospectively frozen replication protocol informed by prior exploratory experiments (đầu file, mục 11) |
