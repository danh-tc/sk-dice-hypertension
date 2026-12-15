# G5: Comparative evaluation, ablation, budget (cycle J)

**Ngày:** 2026-12-15. **Protocol:** v1.0 + DEVIATIONS #2 và #3. **Code:** `9e02e05`. **Outputs:** `482e7bc` (`reports/g5/`).
**Chạy trên máy tác giả, 12 worker:**
- Generation: khoảng 15 phút cho J, cộng 20 phút cho hai cohort sensitivity.
- Phân tích: 2 phút 21 giây.
- Tác giả duyệt chạy lúc 14:45 ("Go g5").

## 0. Kết luận

- **Engineering GO:**
  - Đủ 14/14 tổ hợp generator × B, mỗi tổ hợp 2,280/2,280 query, tất cả paired trên cùng query IDs. 0 runtime error, 0 stalled.
  - `dice_random_m` và `dice_filter` chạy lại có lưu log trùng **2,280/2,280** query với G2: cùng `used`, `rejected`, output đã xác minh và primary CF.
  - 30/30 model hash không đổi.
- **HOLD rule** (coverage của `sk_dice` < 0.80 ở ≥ 3/6 cell): **không kích hoạt** (coverage = 1.000 ở cả 6/6 cell).
- **E2:** ΔSVC-primary (sk_dice − dice_random_m) nằm trong khoảng **+.617 đến +.829**, CI đồng thời loại 0 và |Δ| ≥ δ ở **6/6 cell → "hơn" (better)**. ΔCoverage = 0.
- **So với Filtering:** sk_dice − dice_filter cho SVC-primary +.024 đến +.069. Kết quả là better ở 5/6 cell, equivalent ở rf zero (CI 95%).
  - Đổi lại, SK-DiCE **dùng nhiều evaluation hơn** (khoảng 209 so với 63 mỗi query).
  - CF của SK-DiCE **xa hơn** trên các query cả hai cùng tìm được CF (ΔL1 trung bình +.244 [.212, .276]).
  - Đây là trade-off, không phải superiority thuần.

## 1. E2 (00 §8.1): sk_dice − dice_random_m, B = 1600, CI đồng thời 99.17%, band δ = 0.05

| Cell | n query | ΔSVC-primary [CI đồng thời] | ΔSVC-any [CI đồng thời] | ΔCoverage | Band (SVC-primary) |
|---|---|---|---|---|---|
| rf zero | 251 | +.785 [.712, .854] | +.729 [.646, .809] | 0 | better |
| rf median | 251 | +.733 [.656, .802] | +.681 [.597, .756] | 0 | better |
| rf nan | 251 | +.829 [.765, .889] | +.713 [.635, .787] | 0 | better |
| xgb zero | 509 | +.617 [.553, .676] | +.511 [.446, .572] | 0 | better |
| xgb median | 509 | +.629 [.571, .685] | +.454 [.397, .513] | 0 | better |
| xgb nan | 509 | +.668 [.607, .718] | +.497 [.434, .560] | 0 | better |

- Theo 00 §10.4, ΔCoverage = 0 với CI [0, 0] trong band nên được xếp **equivalent**: không mất coverage.
- Phần lớn mức tăng đến từ việc `dice_random_m` có SVC thấp (.17–.38). Vi phạm của nó chủ yếu là OFF (G3).

## 2. Secondary (CI 95%, band δ)

### 2.1 sk_dice − dice_filter (B = 1600)

| Cell | ΔSVC-primary (= ΔCoverage) | Band |
|---|---|---|
| rf zero | +.024 [.008, .045] | equivalent |
| rf median | +.060 [.033, .090] | better |
| rf nan | +.064 [.035, .095] | better |
| xgb zero | +.059 [.039, .083] | better |
| xgb median | +.069 [.048, .092] | better |
| xgb nan | +.057 [.038, .079] | better |

- `dice_filter` không tìm được CF ở khoảng 6% query (coverage .931–.976): DiCE Random không gặp candidate hợp lệ nào đạt desired class trước khi dừng.
- Mọi output của `dice_filter` đều hợp lệ, nên ΔSVC bằng ΔCoverage.
- Nhiều cell có cận dưới CI 95% chỉ hơi trên δ (ví dụ rf median: cận dưới .033 < δ). Nhãn "better" ở đây dựa trên ước lượng điểm ≥ δ cộng với CI loại 0, theo đúng quy tắc band đã freeze. Mức chênh vì vậy nên được mô tả là nhỏ (khoảng 6 điểm %).

### 2.2 Co-successful queries: proximity, sparsity, kNN, evaluations

Mỗi cặp generator chỉ so trên các query cả hai cùng có primary CF; ΔL1 là chênh lệch trung bình của canonical L1. Tính chung 6 cell:

| Cặp | n co-success | ΔL1 [CI 95%] | Δ số group thay đổi | Δ d_kNN | Δ evaluations |
|---|---|---|---|---|---|
| sk_dice − dice_random_m | 2,280 | +.158 [.124, .193] | −.196 [−.219, −.172] | −.013 [−.014, −.012] | +1.0 [−0.1, 2.1] |
| sk_dice − dice_filter | 2,149 | +.244 [.212, .276] | −.028 [−.049, −.009] | +.004 [.004, .005] | +146 [144, 148] |

- Trung vị L1: sk_dice .319, dice_filter .193, dice_random_m .407.
- Tỷ lệ bị kNN flag (> τ95): trên cặp với random_m, sk_dice .037 so với dice_random_m .064 (Δ −.026 [−.035, −.017]); trên cặp với filter, .034 so với .034 (Δ .000 [−.003, .005]).
- **Trade-off cần báo trung thực:** SK-DiCE đạt coverage và SVC cao nhất, nhưng CF xa hơn Filtering và tốn khoảng 3.4 lần model evaluation.
  - Filtering được lợi vì candidate bị loại không tốn evaluation, nên DiCE dừng sớm hơn.
  - Như vậy không có claim "SK-DiCE hiệu quả hơn về chi phí" hay "SK-DiCE gần hơn".

### 2.3 Ablation (sk_dice − biến thể, B = 1600)

| So sánh | ΔSVC-primary | Band |
|---|---|---|
| sk_dice − sk_dice_k1 (thêm K2 + K3) | +.055 đến +.247 | better ở 6/6 cell |
| sk_dice − sk_dice_k12 (thêm K3) | .000 đến +.014 | equivalent ở 6/6 cell |

- SVC-primary của k1 là .753–.945; của k12 là .986–1.000.
- Chỉ áp K1 là chưa đủ. K2 (child active nhưng bằng ⊥) đóng góp phần lớn phần còn lại; K3 gần như không đóng góp, vì DiCE lấy mẫu trong train range nên hiếm khi ra ngoài D_c.
- Coverage của cả ba biến thể đều bằng 1.000.

### 2.4 Post-hoc sparsity (dice_random − dice_random_m)

- ΔSVC-primary ước lượng 0 đến .002 (CI 95% trong [0, .006]); Δviolation và ΔSDR_OFF tương tự. Equivalent ở 6/6 cell.
- Post-hoc sparsity mặc định **không** tạo thêm hay bớt shortcut.

## 3. Budget curves (pooled, n = 2,280; CI 95% trong file)

| Generator | B | Coverage | SVC-primary | Ledger incumbent | Semantic incumbent | used mean |
|---|---|---|---|---|---|---|
| dice_random_m | 100 | .964 | .435 | .964 | .842 | 100.0 |
| | 400 | 1.000 | .314 | 1.000 | .898 | 209.7 |
| | 1600 | 1.000 | .314 | 1.000 | .898 | 210.0 |
| dice_filter | 100 | .939 | .939 | .939 | .939 | 61.4 |
| | 400 / 1600 | .943 | .943 | .943 | .943 | 62.5 |
| sk_dice | 100 | .957 | .957 | .957 | .957 | 100.0 |
| | 400 / 1600 | 1.000 | 1.000 | 1.000 | 1.000 | 210.6 / 211.1 |

- DiCE Random tự dừng ở khoảng 205–215 evaluation, nên kết quả B = 400 và B = 1600 gần như trùng nhau. Budget chỉ có tác dụng ở B = 100.
- Ở B = 100, sk_dice − dice_filter = +.017 [.001, .034] (equivalent). Ở B = 400 và 1600, chênh lệch là +.057 [.042, .073] (better).
- Mẫu này **ngược** với kịch bản "SK hơn Filtering ở B nhỏ" trong 00 §10.4. Kết quả được báo nguyên trạng: lợi thế nhỏ của SK-DiCE xuất hiện khi budget không bị ràng buộc.
- Với dice_random_m, semantic incumbent (.898) cao hơn rất nhiều so với SVC-primary của generator output (.314). Điều này nhất quán với phát hiện ở G3 là log thường đã có CF hợp lệ.

## 4. Distribution diagnostics (00 §6.3; candidate đã evaluate, B = 1600)

| | dice_random_m | dice_filter | sk_dice |
|---|---|---|---|
| Candidate đã evaluate | 478,900 | 142,417 | 481,200 |
| Tỷ lệ unique | .679 | .402 | .274 |
| Số group thay đổi / candidate | 1.205 | .660 | .495 |
| Tỷ lệ parent = 1 (VIG_WORK / MOD_WORK / TRANSPORT / VIG_REC / MOD_REC) | .116 / .232 / .227 / .076 / .220 | .128 / .279 / .266 / .065 / .243 | .118 / .231 / .227 / .077 / .222 |
| PAD615 trung vị (IQR) | 120 (90–240) | 150 (120–288) | 235 (120–420) |
| PAD660 trung vị (IQR) | 60 (50–157) | 71 (45–180) | 120 (60–272) |

**Diễn giải theo khung đã freeze** (khác biệt giữa *acceptance* và *constructor* trên cùng base sampler, không phải khác biệt về range):
- **Tỷ lệ parent = 1:** của sk_dice gần như trùng dice_random_m, đúng thiết kế (T không đổi parent). Còn `Q | V` (filter) dịch lên.
- **Giá trị minutes:** T lấy mẫu lại child từ Q bị giới hạn vào D (đều trên train range), nên minutes của sk_dice lớn hơn. Đây là nguồn chính khiến L1 của sk_dice lớn hơn filter (§2.2).
- **Tỷ lệ unique thấp của sk_dice:** T đưa child của parent không active về ⊥. Một candidate chỉ đổi child như vậy sẽ thành chính query hoặc một state trùng. Không gian candidate thực tế hẹp hơn, dù số evaluation tương đương dice_random_m.

## 5. Sensitivity (mô tả)

| Sensitivity | Kết quả |
|---|---|
| **DiCE Genetic với mutation đã vá** (uniform(lo, hi), làm tròn theo precision) | SDR_OFF .015–.056 (bản phát hành: .015–.040); coverage .773–.865. RQ1 không đổi: genetic vẫn có SDR_OFF thấp. 0 run stalled trên dữ liệu thật |
| **Loại phụ nữ mang thai** (n = 5,033; 2,337 query-run) | E1: Strong 6/6 (SDR_OFF .514–.738, cận dưới CI đồng thời nhỏ nhất .455). E2: better 6/6 (Δ .583–.802) |
| **DBP = 0 giữ nguyên** (n = 5,097; 2,727 query-run) | E1: Strong 6/6 (.558–.739, cận dưới nhỏ nhất .502). E2: better 6/6 (Δ .625–.809) |
| **K3_obs** (K3 = khoảng quan sát trên train) | SVC và E2 trùng hoàn toàn với hard edit. DiCE lấy mẫu trong train range, nên không có candidate nào vượt khoảng quan sát mà vẫn nằm trong hard edit. Sensitivity này không có tác dụng với cấu hình hiện tại; ghi limitation |

AUROC của model ở cohort sensitivity: min .712 (nopreg) và .713 (dbp0keep).

## 6. Diễn giải theo 00 §10.4 (đã freeze)

| Hàng trong bảng §10.4 | Áp dụng? |
|---|---|
| SK ≈ Filtering trong band | Một phần: equivalent ở rf zero và ở B = 100; các cell khác hơn khoảng 6 điểm %, mức nhỏ |
| SK > Filtering ở B nhỏ, ≈ ở B lớn | **Không**: mẫu ngược lại |
| SK < Filtering | Không về SVC/coverage; **có** về proximity và số evaluation |
| SK tăng proximity / giảm coverage | **Có tăng proximity** (L1 +.244 so với filter, +.158 so với random_m). Coverage không giảm (ΔCoverage = 0 so với random_m) |

**Claim được phép:**
- Dùng structural knowledge như constructor loại bỏ shortcut CF và nâng SVC từ khoảng .17–.38 lên 1.0 trên cùng base sampler (E2).
- So với Filtering, SK-DiCE cho coverage cao hơn một chút nhưng CF xa hơn và tốn evaluation hơn.

**Không claim:**
- SK-DiCE tốt hơn Filtering về mọi mặt.
- SK-DiCE hiệu quả hơn về budget.
- Lợi ích lâm sàng.

Thông điệp chính vẫn là RQ1: failure mode khắc phục được dễ khi đã biết structural knowledge (filter hay constructor đều được); vấn đề là standard CF không dùng knowledge đó.

## 7. Sai khác / limitations

- **Không có deviation mới.** GeCo không có trong so sánh (DEVIATIONS #3).
- `dice_genetic_patched`: mutation được làm tròn theo precision để state nằm trên canonical grid, giống cách random init của DiCE làm.
- K3_obs không phân biệt được với hard edit trong cấu hình này.
- Bảng co-success trong `cosuccess_proximity_knn_evals.csv` (commit `482e7bc`) có cột `n_queries` bị phóng đại do pivot. Số đúng là 251 (RF) và 509 (XGB) mỗi cell. Các thống kê khác không bị ảnh hưởng; code đã sửa cho lần chạy sau.

## 8. Files

- `reports/g5/`:
  - kết quả chính: `g5_summary.json`, `E2.csv`, `secondary_contrasts.csv`, `cosuccess_proximity_knn_evals.csv`;
  - budget và diagnostics: `budget_curves_pooled.csv`, `budget_curves_by_cell.csv`, `distribution_diagnostics.csv`, `cells.csv`;
  - kiểm tra: `completeness.csv`, `regen_vs_g2.csv`;
  - sensitivity: `sens_genetic_patched.csv`, `sens_k3obs_E2.csv`, `sens_cohorts_summary.csv`, `sens_<T>_{cells,E2,model_metrics}.csv`, `exclusion_log_J_<T>.csv`.

## 9. Quyết định đề xuất

**GO G5** (engineering đạt; HOLD rule không kích hoạt). Dừng để tác giả review; **chưa bắt đầu G6** (replication trên cycle I).
