# G3: Semantic shortcut identification (cycle J)

**Ngày:** 2026-12-15 (cập nhật theo review của tác giả: chi phí shortcut, tiêu chí ON-only, phạm vi kết luận kNN; outputs `5a062a3`, E1 không đổi). **Protocol:** v1.0 + DEVIATIONS #2 và #3 (đã duyệt).
**Code:** `359a339`. **Outputs:** `2ddbf47` (`reports/g3/`).
**Chạy:** trên máy tác giả, 12 worker, 54 giây. Tác giả duyệt chạy G3 lúc 14:24 ("go g3").

## 0. Kết luận

- **Engineering GO:** P1 đạt ở 30/30 model (max |Δp| = 0.0). 100% primary CF của các standard generator được phân loại.
- **Research decision (tiêu chí đã freeze, không sửa): GO — Strong.**
  - Ở `dice_random`, cận dưới CI đồng thời 99.17% của SDR_OFF ≥ 0.10 ở **6/6** cell. Cận dưới thấp nhất là .457 (xgb median).
  - Cả 6 cell có 5/5 seed ≥ ρ.
- **kNN branch: "kNN does not detect"** (cả 6/6 cell), giới hạn ở kNN (Gower, k = 5) với ngưỡng τ95; sensitivity k = 1 cho 2 cell partial.
  - kNN thường **xếp hạng** shortcut CF xa hơn so với CF khác (AUROC .63–.94).
  - Nhưng ngưỡng τ95 gần như không flag được shortcut CF nào: Recall@τ95 từ .000 đến .192.
  - Theo 00 §10.3, contribution được viết theo hướng: codebook-based diagnostics bổ sung cho kNN plausibility.
- **Không** diễn giải khác biệt `dice_random` vs `dice_genetic` thành do search strategy (xem §5).

## 1. Đã làm gì và lệnh chạy lại

```bash
python -m pytest -q          # 69 passed
python scripts/g3_analyze.py --run outputs/g2/J --out reports/g3 --big-out outputs/g3/J --workers 12
```

- Không retrain. Mọi dự đoán lại dưới `off_mask`, `on_literal` và `clip_D` là evaluation-time: tổng 775,496 dòng, không tính vào budget (`evaltime_predictions.csv`).
- **Bootstrap:** theo participant (SEQN), B = 2000, percentile, seed 2027. CI đồng thời theo Bonferroni cho 6 cell, mức 1 − 0.05/6 ≈ 99.17%.
- **Số query và số người:**
  - RF: 251 query (5 seed) từ **175** participant khác nhau.
  - XGB: 509 query từ **379** participant.
  - Bootstrap resample theo participant, nên không coi query là các quan sát độc lập.

## 2. E1: SDR_OFF (primary CF, denominator = query có primary CF)

| Generator | Cell | n CF / n query | SDR_OFF | CI đồng thời 99.17% | CI 95% | Trên toàn bộ eligible |
|---|---|---|---|---|---|---|
| dice_random | rf zero | 251 / 251 | **.693** | [.612, .769] | [.632, .752] | .693 |
| | rf median | 251 / 251 | **.582** | [.497, .659] | [.520, .638] | .582 |
| | rf nan | 251 / 251 | **.777** | [.707, .845] | [.724, .828] | .777 |
| | xgb zero | 509 / 509 | **.540** | [.479, .597] | [.494, .586] | .540 |
| | xgb median | 509 / 509 | **.517** | [.457, .575] | [.473, .558] | .517 |
| | xgb nan | 509 / 509 | **.607** | [.548, .667] | [.563, .648] | .607 |
| dice_genetic | rf zero | 227 / 251 | .040 | [.009, .082] | [.013, .072] | .036 |
| | rf median | 200 / 251 | .015 | [.000, .041] | [.000, .034] | .012 |
| | rf nan | 212 / 251 | .038 | [.009, .074] | [.014, .066] | .032 |
| | xgb zero | 451 / 509 | .020 | [.005, .040] | [.009, .034] | .018 |
| | xgb median | 436 / 509 | .023 | [.007, .043] | [.009, .037] | .020 |
| | xgb nan | 447 / 509 | .018 | [.004, .037] | [.007, .031] | .016 |

**Áp tiêu chí đã freeze:**
- Strong: `dice_random` đạt cận dưới đồng thời ≥ .10 ở 6/6 cell → **đạt**.
- Narrowed: `dice_random` 6/6, `dice_genetic` 0/6.

**Seed variability** (`sdr_seed_variability.csv`):
- dice_random: mean ± SD từ .517 ± .050 (xgb median) đến .784 ± .123 (rf nan). Mọi cell có 5/5 seed ≥ ρ.
- dice_genetic: mean .015–.043; có đúng 1 seed ≥ ρ (rf nan).

**SDR_OFF có điều kiện** (trên primary CF OFF-inconsistent):
- dice_random: .865–.961.
- dice_genetic: .370–.800, nhưng n nhỏ (8–27 CF mỗi cell).

## 3. ON và DOM (secondary)

- **SDR_ON** (chỉ áp dụng cho median và nan; với zero thì *not identifiable*):
  - dice_random: .010–.016.
  - dice_genetic: .015–.047.
  - *Sửa theo review:* tiêu chí 03 §G3 tính trên **ON-only** primary CF (không phải mọi CF ON-inconsistent). Số ON-only là: random 18 / 5 / 11 / 5 (rf median, rf nan, xgb median, xgb nan); genetic 4 / 9 / 42 / 55.
  - Như vậy < 30 ở 6/8 cell. Chỉ có genetic xgb median (n ON-only = 42) và genetic xgb nan (55) đủ n; ở hai cell này SDR_ON là .041 [.022, .060] và .047 [.028, .067].
  - Các cell còn lại được báo là **không đủ n**, không kết luận.
- **SDR_DOM = 0** ở mọi cell. Có rất ít primary CF DOM-inconsistent (0–5 mỗi cell), và không CF nào mất validity khi clip.

## 4. Violation, coverage, SVC (mô tả, 95% CI trong `sdr_by_cell.csv`)

| Generator | Coverage | SVC-primary | Violation (primary) |
|---|---|---|---|
| dice_random | 1.000 | .171–.383 | .617–.829 |
| dice_genetic | .797–.904 | .721–.809 | .055–.164 |
| dice_filter | .931–.976 | .931–.976 | 0 (theo thiết kế, không phải bằng chứng superiority) |

- **Loại violation ở dice_random:** OFF-only chiếm ưu thế (160–331 mỗi cell).
- **Loại violation ở dice_genetic:** ON-only nhiều hơn OFF-only (4–55 so với 5–15).
- **Rule taxonomy:** ở dice_random, K1 chiếm đa số ở mọi group: VIG_WORK 544, VIG_REC 395, MOD_REC 257. Genetic lệch về K2 (`rule_taxonomy.csv`).
- **Post-hoc sparsity** (dice_random − dice_random_m): hiệu violation từ 0 đến −.002, CI chứa hoặc chạm 0. Post-hoc gần như không tạo vi phạm mới.
- **post_filter** (lọc output dice_random theo V): coverage .27–.32 (RF) và .49–.55 (XGB).

## 5. Mechanism (RQ1b, mô tả)

**Candidate-level** (log của dice_random, B = 1600):
- 56–59% candidate là OFF-only.
- **Induced flip rate**, denominator = mọi OFF-only candidate: .212 (xgb median) đến .436 (rf zero).
- **Induced flip rate**, denominator = OFF-only candidate đạt desired class: **.847–.908**. Nghĩa là phần lớn OFF-only candidate đạt desired class sẽ mất desired class khi che child không active bằng `off_mask`.

**Chi phí shortcut** (primary CF OFF-dependent của dice_random; *sửa 2026-12-15 theo review*). Giá trị child bị bật **tách theo đơn vị**, không gộp:
- Days: trung vị 2–4 ngày.
- Minutes: trung vị 121–221 phút; tỷ lệ ≤ 15 phút là .007–.167.
- SMD650 (điếu/ngày): trung vị 11–15.
- Log có CF semantic-valid đạt desired class ở .801–.920 query.
- Có CF semantic-valid **gần hơn hẳn** primary CF (canonical L1 nhỏ hơn) ở **.553–.770** query OFF-dependent (CI 95% theo cell):

| Cell | n OFF-dep | Có CF hợp lệ trong log | CF hợp lệ gần hơn hẳn [CI 95%] |
|---|---|---|---|
| rf zero | 174 | .920 | .770 [.708, .832] |
| rf median | 146 | .801 | .644 [.571, .715] |
| rf nan | 195 | .846 | .641 [.575, .711] |
| xgb zero | 275 | .815 | .633 [.571, .693] |
| xgb median | 263 | .829 | .578 [.517, .640] |
| xgb nan | 309 | .845 | .553 [.498, .611] |

Có CF hợp lệ trong log **không** đồng nghĩa với có CF hợp lệ gần hơn; bảng trên báo riêng hai tỷ lệ. Ở khoảng 55–77% query, DiCE Random trả về CF dựa vào shortcut dù trong log của chính nó đã có CF hợp lệ gần hơn. Đây là đặc điểm của cách DiCE Random chọn output (lấy ngẫu nhiên 4 trong các CF valid), không phải tính chất của mọi cách sửa.

Ở dice_genetic, số CF OFF-dependent rất nhỏ (3–10 mỗi cell), nên không diễn giải.

**Encoding contrasts** (paired, CI 95%):
- SDR_OFF nan − zero: +.084 [.007, .159] (rf), +.067 [.011, .122] (xgb).
- SDR_OFF median − zero: −.112 [−.193, −.032] (rf), −.024 [−.078, .029] (xgb).
- Với zero, SDR_OFF vẫn là .54–.69. Shortcut **không chỉ** là vấn đề của median imputation.

**Generator association, không phải causal attribution:**
- SDR_OFF của dice_random cao hơn dice_genetic rất nhiều.
- Nhưng hai generator khác nhau ở nhiều điểm cùng lúc: initialization (KD-tree từ train so với sampling ngẫu nhiên), số evaluation thực tế (409 so với 218), coverage (.87 so với 1.0), và cách chọn output.
- G3 không tách được các yếu tố này, nên chỉ báo là association.

## 6. kNN plausibility (RQ1c)

Pooled primary CF của dice_random và dice_genetic theo cell. Nhãn = OFF-dependent. τ95 được tính trên factual test rows **của từng model** (cell × seed, vì mỗi seed có train reference riêng).

| Cell | n CF (OFF-dep) | AUROC [CI 95%] | Recall@τ95 | FPR@τ95 | Nhãn cell |
|---|---|---|---|---|---|
| rf zero | 478 (183) | .840 [.801, .876] | .005 | .000 | does not detect |
| rf median | 451 (149) | .786 [.744, .827] | .000 | .000 | does not detect |
| rf nan | 463 (203) | .937 [.910, .960] | .069 | .000 | does not detect |
| xgb zero | 960 (284) | .705 [.670, .741] | .074 | .030 | does not detect |
| xgb median | 945 (273) | .631 [.592, .667] | .026 | .027 | does not detect |
| xgb nan | 956 (317) | .835 [.806, .862] | .192 | .029 | does not detect |

**Sensitivity** (`knn_detection.csv`):
- Penalty NaN 0.5, Euclidean/nan-euclidean và k = 10 đều cho does not detect.
- Với k = 1, cell rf nan và xgb nan thành partial (recall .236 và .312). Đây không phải kết luận đảo chiều (không có sensitivity nào cho *detects*), nên nhãn cell giữ theo primary.
- Euclidean với nan cho AUROC < .5 (.48, .41): thứ tự xếp hạng đảo theo distance family. Đây là limitation đã ghi sẵn cho encoding nan.
- Partial AUROC giảm dần theo tertile canonical L1 (ví dụ rf median .893 → .493). Một phần tín hiệu xếp hạng đến từ khoảng cách tới query, không chỉ từ "độ lạ" của CF.

**Branch: "kNN does not detect" (6/6), với kNN và ngưỡng τ95 đã freeze.**
- Kết luận chỉ áp dụng cho kNN plausibility với cấu hình đã kiểm chứng (Gower L1 trong encoded space, k = 5, τ95), không khái quát sang các phương pháp plausibility khác.
- AUROC xếp hạng vẫn cao ở một số cell (tới .937 ở rf nan).
- Sensitivity k = 1 cho hai cell partial (rf nan, xgb nan).
- Lý do chính là recall: hầu hết shortcut CF nằm trong vùng mà factual test rows cũng đạt tới.
- Diễn giải theo 00 §10.3: codebook-based diagnostics xác định được shortcut mà kNN plausibility ở ngưỡng τ95 bỏ sót.

## 7. Sai khác / limitations

- τ95 được tính theo model (cell × seed) thay vì pooled theo cell. Đây là chi tiết implementation, ghi ở đây và không phải deviation về định nghĩa.
- Cell RF có 175 participant, nên CI rộng hơn XGB. ON-shortcut thiếu n ở 6/8 cell.
- Có một pandas FutureWarning (fillna downcasting) ở `scripts/g3_analyze.py:197`. Cảnh báo này không ảnh hưởng kết quả với pandas 2.2.3 đang pin.
- Mọi kết luận chỉ là về "validity phụ thuộc cách encoder biểu diễn trạng thái mâu thuẫn" trên cùng classifier. Không có diễn giải lâm sàng hay nhân quả.

## 8. Files

- `reports/g3/`:
  - kết quả chính: `g3_summary.json`, `E1_sdr_off.csv`, `sdr_by_cell.csv`, `sdr_by_seed.csv`, `sdr_seed_variability.csv`;
  - so sánh và mechanism: `secondary_contrasts.csv`, `mechanism_candidate_flip.csv`, `mechanism_shortcut_cost.csv`, `rule_taxonomy.csv`, `violation_types_by_cell.csv`;
  - kNN và các bảng khác: `knn_detection.csv`, `post_filter.csv`, `p1_check.csv`, `evaltime_predictions.csv`, `query_participant_counts.csv`.
- Trên máy tác giả (không commit): `outputs/g3/J/primary_dependence.csv.gz`, `per_query.csv.gz`.

## 9. Quyết định đề xuất

**GO — Strong** (giữ framing; G4 được phép theo 03 §G3). Dừng để tác giả review; **chưa bắt đầu G4**.
