# Gate acceptance criteria (GO / HOLD) — v1.0-rc2

Nguyên tắc chung:
- **Engineering GO** (pipeline đúng, tái lập được) và **research GO** (kết quả đủ để giữ claim) được đánh giá riêng.
- HOLD = dừng, báo cáo, chờ tác giả quyết định; **không** tự sửa protocol để vượt gate.
- Không gate nào yêu cầu SK-DiCE vượt GeCo hay Filtering.
- Mỗi gate kết thúc bằng một report ngắn (tiếng Việt): đã làm gì, lệnh chạy lại, bảng kết quả có denominator, sai khác, blocker, file paths, GO/HOLD.

---

## G0 — Literature audit và freeze protocol

| GO khi | HOLD khi |
|---|---|
| Tác giả final-review rc2 (rc1: CONDITIONAL GO, 2026-12-15); các quyết định ở 00 §13 đã duyệt; tag `protocol-v1.0` tạo trên commit merge | Tác giả yêu cầu đổi RQ, scope hay nhóm SMQ → sửa protocol, duyệt lại |
| Ba tài liệu GeCo, Asael, Leofante có thông tin thư mục đã xác minh (01 §1) — **đạt** | Phát hiện công trình đã định lượng shortcut dependence do skip pattern → đánh giá lại novelty trước khi code |

## G1 — Dataset preparation và knowledge extraction

**Engineering GO (tất cả):**
1. SHA256 của mọi XPT (10 file: DEMO/BPX/BMX/PAQ/SMQ × I/J) được ghi; không sửa raw.
2. Bảng exclusion theo lý do, theo cycle (02 §6.2); cohort count và prevalence báo cáo.
3. **100% factual rows thoả mọi rule** trong `rule_registry_v1.csv` ở cả hai cycle.
4. Unit tests qua: validator (factual hợp lệ, OFF-inc, ON-inc, DOM-inc, unknown, refused, biên), encoder roundtrip trên V, tính chất P1–P3 của `child / off_mask / on_literal` (00 §3.3) cho PAQ và cho chuỗi lồng SMOKING (enumeration 18 trạng thái × 3 encoding), activation đệ quy, median/mode fit chỉ trên train.
5. Kiểm tra J với repo cũ: cohort PAQ-only của J khớp n = 5111 / 1189 positives (hoặc giải thích chênh lệch do exclusion mới như DBP = 0).

**SMQ inclusion (tất cả S1–S6 ở 02 §4.4; S6 = correctness của canonical `SMK_STATUS`, encoder one-hot và diagnostics lồng):** đạt → GO SMQ (22 feature canonical, 23 cột model input). Không đạt → **HOLD SMQ**, tiếp tục PAQ-only (19 feature), ghi deviation. Đây không chặn G2.

**HOLD toàn gate khi:** factual rows vi phạm rule mà không giải thích được bằng codebook; hoặc cohort I < 3000 (không đủ cho replication có ý nghĩa).

## G2 — Standard DiCE benchmark (J)

**Engineering GO:**
1. 30 model J (2 classifier × 3 encoding × 5 seed) train xong; AUROC, AUPRC báo cáo. **Sanity floor:** AUROC ≥ 0.65 ở mọi model (repo cũ: 0.72–0.75). Dưới mức này → HOLD (model gần ngẫu nhiên, CF analysis không có ý nghĩa).
2. `dice_random`, `dice_genetic`, `dice_random_m`, `dice_filter` chạy trên mọi query; lỗi runtime < 1% query (lỗi được log, không bị bỏ qua).
3. `BudgetLedger` (00 §6.1) có unit test: số dòng đếm = số dòng thật; batch vượt trần chỉ evaluate `r` dòng đầu, phần còn lại nhận `p = 1.0` và `unevaluated`; **không raise exception**; candidate bị filter không được đếm; output không có trong log bị loại (`unverified_outputs`); incumbent khớp tính tay trên log tổng hợp. Báo `used`, `exhausted`, `unverified_outputs` cho mọi run.
4. Query IDs được freeze và lưu **trước** khi chạy generator.
5. Smoke run (seed 42, 10 query/cell) trước full run.

**Research note (không phải điều kiện):** báo coverage, violation, SDR sơ bộ; không diễn giải trước G3.

### G2a — GeCo feasibility check (timebox: 1 ngày làm việc)

Chạy **trước** full experiment G5. Tiêu chí:

| ID | Kiểm tra | Đạt khi |
|---|---|---|
| F1 | Cài đặt | GeCo.jl commit `7b8c430` chạy được `explain` trên ví dụ có sẵn (credit hoặc adult) với Manifest gốc **hoặc** với dependency cập nhật tối thiểu, không sửa `src/components/*` |
| F2 | Kết nối model | `classifier::Function` gọi `BudgetLedger` (RF và XGB, cả 3 encoding) qua PyCall/juliacall; dự đoán trên 100 dòng train khớp Python với sai khác ≤ 1e-9 |
| F3 | Knowledge | Mỗi dependency group là `@GROUP`; K1–K3 viết bằng `@PLAF`; trên 10 query, 100% CF GeCo trả về thoả validator Python |
| F4 | Budget | Mọi lời gọi model của GeCo đi qua `BudgetLedger`; ledger cắt đúng ở B mà không làm GeCo crash (không exception); output GeCo được xác minh qua log; incumbent tính được từ log; ≥ 95% query kết thúc tự nhiên ≤ B với cấu hình đã chọn |
| F5 | Runtime | Trung vị ≤ 10 s/query (để toàn bộ GeCo ≤ ~8 giờ CPU, 04 §2) |

- Đạt F1–F5 → **GO GeCo** (constrained baseline chính).
- F1 thất bại với cả Manifest gốc và cập nhật tối thiểu, hoặc F2/F3 không thể đạt trong timebox → **GeCo infeasible**: dùng "GeCo-style group sampling" (00 §6), ghi lý do kỹ thuật cụ thể, thu hẹp claim prior-art comparison. Đây là HOLD cho baseline GeCo, **không** HOLD cho dự án.
- F4/F5 thất bại nhưng F1–F3 đạt → giảm `max_num_generations` / population để vừa B, ghi deviation; nếu vẫn không vừa, báo GeCo với budget thật (không gọi là matched).

## G3 — Semantic shortcut identification (J)

**Engineering GO:** P1 (factual predictions giống hệt giữa `child`, `off_mask`, `on_literal`, sai khác ≤ 1e-12) ở 30/30 model; mọi primary CF của standard generators được phân loại OFF/ON/DOM/consistent; SDR tính với denominator đúng.

**Research decision (freeze; 00 §8.1, §10.1).** Dựa trên **effect size và CI**, không dựa trên test `SDR > 0`. Ngưỡng practical relevance `ρ = 0.10`; CI đồng thời Bonferroni cho 6 cell (mức ≈ 99.17%).

| Mức | Điều kiện | Quyết định |
|---|---|---|
| **GO — Strong** | cận dưới CI đồng thời của `SDR_OFF(dice_random)` ≥ 0.10 ở **6/6** cell (classifier × encoding) | Giữ framing; tiếp G4 |
| **GO — Narrowed** | ước lượng điểm ≥ 0.10 **và** cận dưới CI đồng thời > 0.05 ở **≥ 4/6** cell, ở ít nhất một standard generator | Tiếp G4; framing nhấn mạnh phụ thuộc generator × representation |
| **HOLD** | Không đạt | Dừng; báo negative result; tác giả chọn: (a) chuyển trọng tâm sang semantic violations "vô hại" và vai trò encoding, hoặc (b) dừng paper. Không sửa thiết kế để tìm lại shortcut |

**kNN branch (00 §7.3, §10.3):** phân loại *detects / does not detect / partial* theo tiêu chí đã freeze. Mọi nhánh đều GO; nhánh chỉ quyết định cách viết contribution. Distance family Gower-type L1 giống nhau cho mọi encoding; sensitivity bắt buộc (penalty NaN, nan-euclidean/euclidean, k) được báo; cell có kết luận đảo chiều giữa sensitivity được xếp **Partial**. Không đổi ngưỡng sau khi xem kết quả.

**ON-shortcut:** báo với CI cho median và nan; với zero ghi "not identifiable". Nếu n ON-only primary CF < 30 trong một cell, báo "insufficient n", không kết luận.

## G4 — SK-DiCE implementation

**Engineering GO (tất cả):**
1. 100% CF của `sk_dice` thoả K1–K3 trên smoke run (by construction; test tự động).
2. Classifier không đổi: hash của model file trước/sau giống nhau; không retrain.
3. **Matched search configuration** (00 §6.3): unit test cho thấy `dice_random_m`, `dice_filter`, `sk_dice` dùng cùng feature range, cùng `features_to_vary`, post-hoc tắt, và với cùng seed sinh **cùng chuỗi candidate thô** `x̃`; `T` không đổi parent, root và `x_free`; `T(x) = x` với mọi `x ∈ V`.
4. Cùng seed → cùng output (deterministic) trên 2 lần chạy.
5. Budget đếm qua `BudgetLedger` giống mọi generator khác.
6. Ablation `sk_dice_k1`, `sk_dice_k12` chạy được và vi phạm đúng loại rule kỳ vọng (K2/K3 có thể vi phạm, K1 không).

**HOLD khi:** không thể giữ budget accounting giống các generator khác (so sánh không công bằng) → sửa trước khi G5.

## G5 — Comparative evaluation và ablation (J)

**Engineering GO:** mọi cell (classifier × encoding × generator × seed × B) hoàn tất; số query đầy đủ; mọi so sánh paired trên cùng query IDs.

**Research:** không có điều kiện superiority. Báo theo bảng diễn giải 00 §10.4:
- E2: `ΔSVC-primary = sk_dice − dice_random_m` tại B = 1600, CI đồng thời, band δ; kèm `ΔSVC-any`, `ΔCoverage`.
- `dice_random − dice_random_m`: ảnh hưởng của post-hoc sparsity mặc định lên violation và SDR.
- **Distribution diagnostics** (00 §6.3) cho các generator matched: tỉ lệ parent = 1, phân phối child, số group thay đổi, tỉ lệ unique.
- `sk_dice − dice_filter`, `sk_dice − geco`: Δ và CI, phân loại theo band δ = 0.05 (tương đương / hơn / kém / không kết luận).
- Proximity, sparsity, kNN, model evaluations: paired trên co-successful queries + coverage.
- Budget curves B ∈ {100, 400, 1600}: generator output **và** ledger incumbent.
- Ablation K1 / K1+K2 / K1–K3.
- Sensitivity: DiCE Genetic với mutation đã vá; loại phụ nữ mang thai; K3_obs; DBP = 0 giữ nguyên.

**HOLD khi:** coverage của `sk_dice` < 0.80 ở ≥ 3/6 cell (method không dùng được trong thực tế) → báo, chờ tác giả quyết định có giữ RQ2 dạng "verification tool" hay không. Không tune SK-DiCE trên test.

## G6 — Cross-cycle replication (I)

Pipeline frozen, model train lại trên I, cùng generators (GeCo nếu GO ở G2a), cùng B = 1600 (không chạy budget curves và ablation trên I).

| Mức | Điều kiện | Diễn giải |
|---|---|---|
| **Replicated** | Tiêu chí G3 (Strong hoặc Narrowed) đạt trên I, cùng chiều với J | Claim áp dụng cho cả hai cycles |
| **Partial** | Cùng chiều ở ≥ 4/6 cell nhưng không đạt ngưỡng CI | "Directionally consistent"; thu hẹp claim |
| **Not replicated** | Còn lại | Báo; claim giới hạn ở J; thảo luận |

RQ2 trên I: báo ΔSVC-primary và ΔSVC-any (`sk_dice − dice_random_m`, `sk_dice − dice_filter`) và CI; không có điều kiện.
Mọi mức đều cho phép G7; mức quyết định cách viết.

## G7 — Manuscript preparation

**GO khi:**
1. Mỗi claim trong abstract/contribution ánh xạ tới một bảng/hình có denominator và CI (claims–evidence table trong repo).
2. Không có "first", "novel method", "state-of-the-art"; SK-DiCE được mô tả là mechanism verification tool.
3. Mọi deviation được liệt kê trong supplementary.
4. Limitations bắt buộc: measured BP label (không medication, không survey weights); chỉ tree models; chỉ DiCE/GeCo; record consistency ≠ clinical feasibility; mask/literal là intervention cụ thể, không chứng minh mọi sửa đều thất bại; DiCE 0.12 bug; vai trò KD-tree init của Genetic chỉ là association; quy ước NaN mismatch trong kNN; GeCo dùng search domain khác DiCE.
5. Reference đã xác minh (01 §4), kể cả số trang còn thiếu.
