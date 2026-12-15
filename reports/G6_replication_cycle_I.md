# G6: Cross-cycle replication trên NHANES 2015–2016 (cycle I)

**Ngày:** 2026-12-15. **Protocol:** v1.0 + DEVIATIONS #2, #3.

**Code:**
- `d91a100`: `g6_query_keys.py`, `g6_analyze.py`.
- `6495c89`: sửa nhãn encoding "nan" khi đọc bảng so sánh J với I.

**Outputs:** `b842de6`, bảng so sánh chạy lại ở `cccf2b0` (`reports/g6/`).

**Chạy trên máy tác giả, 12 worker:**

| Bước | Thời gian |
|---|---|
| Train 30 model | vài giây/model |
| Generation (300 task) | 5 phút 07 giây |
| `g3_analyze` | 49 giây |
| `g6_analyze` | 19 giây |

Không có lỗi runtime. Chỉ có `FutureWarning` của pandas, giống ở J.

## 0. Kết luận

- **Replication level: Replicated.** G3 rule áp trên I ra **Strong ở 6/6 cell**: cận dưới CI đồng thời của `dice_random` SDR_OFF ≥ ρ ở cả 6 cell, cùng chiều với J.
- **E2 replicate:** sk_dice − dice_random_m có ΔSVC-primary từ **+.627 đến +.818**, band **better ở 6/6** (CI đồng thời). ΔCoverage = 0.
- **Lợi thế coverage nhỏ của SK-DiCE so với Filtering ở J không replicate:**
  - Trên I, ΔSVC-primary là 0 đến +.046. Band: **equivalent ở 1 cell, inconclusive ở 5 cell**.
  - Pooled: +.035 [.022, .052], inconclusive.
  - Inconclusive **không** có nghĩa là tương đương. Trên I không đủ bằng chứng cho "SK-DiCE hơn" theo band đã freeze, cũng không đủ cho "tương đương".
  - Trade-off chi phí và proximity replicate: Filtering dùng khoảng 52–63 evaluation so với khoảng 206 của SK-DiCE, và CF của Filtering gần hơn (ΔL1 +.273).
- **Engineering:** query-key check exact trên cả J và I. Mọi generator đều 1044/1044 query, 0 lỗi, 0 stalled. P1 đạt 30/30 model.
- Không thay đổi model, generator, threshold hay tiêu chí nào. Không tune SK-DiCE trên I.

## 1. Pipeline (frozen, 03 §G6)

- Train lại model trên I: cùng config, 30 model (2 classifier × 3 encoding × 5 seed). Không pool với J và không transfer model.
- Cùng query rule (dương tính dưới cả 3 encoding; cap 200 cho mỗi cặp classifier × seed).
- Generator: `dice_random`, `dice_genetic`, `dice_random_m`, `dice_filter`, `sk_dice`, đều ở B = 1600.
- Không chạy budget curve và ablation trên I, theo 03 §G6. GeCo đã bỏ (DEVIATIONS #3).

**Lệnh chạy lại:**
```
python scripts/g2_train.py --cycle I --out outputs/g2
python scripts/g2_generate.py --run outputs/g2/I --workers 12 --generators dice_random dice_genetic dice_random_m dice_filter sk_dice
python scripts/g6_query_keys.py --run outputs/g2/J --out reports/g6/query_keys_J.csv
python scripts/g6_query_keys.py --run outputs/g2/I --out reports/g6/query_keys_I.csv
python scripts/g3_analyze.py --run outputs/g2/I --out reports/g6/g3_I --big-out outputs/g3/I --workers 12
python scripts/g6_analyze.py --run outputs/g2/I --g3 reports/g6/g3_I --j-g3 reports/g3 --j-g5 reports/g5 --out reports/g6 --workers 12
```

## 2. Cohort, model, query

| | J | I |
|---|---|---|
| Cohort n | 5,083 | 5,402 |
| AUROC (min–max) | .724–.764 | rf .718–.769; xgb .716–.758 |
| Query mỗi encoding (rf / xgb) | 251 / 509 | **88 / 260** |
| Số người có query (rf / xgb) | 175 / 379 | 65 / 203 |
| queries_sha256 | — | `dd0a37ac…` |

- I có ít query hơn J, nhất là với RF. Nguyên nhân là prevalence của I thấp hơn (đã ghi ở G1) và RF dự đoán dương tính ít hơn.
- CI của các cell RF trên I vì vậy rộng hơn rõ rệt.

## 3. Query-key check (yêu cầu thêm của tác giả)

`g6_query_keys.py` so khớp chính xác multiset key `(clf, seed, SEQN)` trong output với `queries.csv`, cho từng thư mục mode × generator và từng model.

| Run | queries.csv | Thư mục kiểm tra | Kết quả |
|---|---|---|---|
| J (validate) | n 760; trùng key 0; trùng order 0 | 19 tổ hợp mode × generator (full, B100, B400, B1600) | 2280/2280 mỗi tổ hợp; thiếu 0, thừa 0, trùng 0 → `all_exact` true |
| I | n 348; trùng key 0; trùng order 0 | 5 generator | 1044/1044 mỗi generator; thiếu 0, thừa 0, trùng 0 → `all_exact` true |

## 4. E1 replication: `dice_random` SDR_OFF, CI đồng thời 99.17%

| Cell | J: est [CI đồng thời] (n) | I: est [CI đồng thời] (n) | Cận dưới ≥ ρ trên I? |
|---|---|---|---|
| rf zero | .693 [.612, .769] (251) | .716 [.594, .830] (88) | ✓ |
| rf median | .582 [.497, .659] (251) | .705 [.569, .833] (88) | ✓ |
| rf nan | .777 [.707, .845] (251) | .773 [.660, .872] (88) | ✓ |
| xgb zero | .540 [.479, .597] (509) | .565 [.478, .654] (260) | ✓ |
| xgb median | .517 [.457, .575] (509) | .550 [.459, .638] (260) | ✓ |
| xgb nan | .607 [.548, .667] (509) | .592 [.506, .667] (260) | ✓ |

n là số query; mẫu số của SDR là số query có CF, và với `dice_random` coverage = 1.

### `dice_genetic` trên I

SDR_OFF là **.043–.188**; cận dưới CI đồng thời từ 0 đến .049. Trên J, con số là .015–.040.

| Cell | SDR_OFF | n CF |
|---|---|---|
| rf nan | .188 [.049, .338] | 69 |
| Các cell còn lại | .043–.076 | 66–237 |

- Genetic vẫn thấp hơn Random rất nhiều, nhưng trên I cao hơn J một chút, và cell rf nan đạt est ≥ ρ.
- Narrowed rule cho genetic: 0/6 cell, vì cần est ≥ ρ ở ≥ 4 cell.
- Như ở J, chỉ claim association với KD-tree init.

### Kết quả khác của G3 trên I

| Phần | Kết quả |
|---|---|
| P1 | 30/30 model; max abs diff 0 |
| ON-only | n = 0–2 mỗi cell → insufficient n ở cả 6/6 cell. Không claim gì về SDR_ON trên I |
| DOM-dep | 0 ở mọi cell |
| kNN (Gower, k = 5, τ95) | Không phát hiện ở 6/6 cell: recall .000–.124 (AUROC .595–.951). Sensitivity k = 1 đạt "partial" ở 2 cell nan (recall .235 và .296), giống mẫu ở J |
| Mechanism | Tỷ lệ query có CF hợp lệ ngữ nghĩa **gần hơn hẳn** trong log: .601–.855. Trên J là .553–.770 |

## 5. E2 trên I: sk_dice − dice_random_m, B = 1600, CI đồng thời, δ = .05

| Cell | n | ΔSVC-primary [CI đồng thời] | ΔSVC-any [CI đồng thời] | Band | J ΔSVC-primary |
|---|---|---|---|---|---|
| rf zero | 88 | +.773 [.647, .873] | +.705 [.577, .825] | better | +.785 |
| rf median | 88 | +.784 [.676, .889] | +.659 [.542, .767] | better | +.733 |
| rf nan | 88 | +.818 [.709, .907] | +.727 [.609, .836] | better | +.829 |
| xgb zero | 260 | +.642 [.559, .726] | +.527 [.442, .615] | better | +.617 |
| xgb median | 260 | +.627 [.539, .714] | +.492 [.403, .581] | better | +.629 |
| xgb nan | 260 | +.654 [.573, .729] | +.531 [.442, .605] | better | +.668 |

- ΔCoverage = 0 [0, 0], equivalent ở 6/6 cell.
- SVC-primary của `dice_random_m` trên I là .182–.373. Của `sk_dice` là 1.000, đúng theo cấu tạo: violation = 0 by construction không phải superiority.
- **Post-hoc** (dice_random − dice_random_m): Δviolation, ΔSDR_OFF và ΔSVC nằm trong khoảng −.004 đến +.004, equivalent ở 6/6 cell.

## 6. SK-DiCE vs Filtering trên I (CI 95%, band δ)

| Cell | n | Coverage của filter | ΔSVC-primary (= ΔCoverage) [CI 95%] | Band | J (B = 1600) |
|---|---|---|---|---|---|
| rf zero | 88 | .977 | +.023 [0, .059] | inconclusive | +.024, equivalent |
| rf median | 88 | 1.000 | 0 [0, 0] | equivalent | +.060, better |
| rf nan | 88 | .966 | +.034 [0, .074] | inconclusive | +.064, better |
| xgb zero | 260 | .954 | +.046 [.023, .072] | inconclusive | +.059, better |
| xgb median | 260 | .962 | +.038 [.018, .062] | inconclusive | +.069, better |
| xgb nan | 260 | .962 | +.038 [.018, .064] | inconclusive | +.057, better |
| Pooled | 1044 | | +.035 [.022, .052] | inconclusive | +.057 [.042, .073], better |

### Co-successful queries, pooled

ΔL1 là chênh lệch trung bình của canonical L1, chỉ tính trên query mà cả hai generator đều có primary CF.

| Cặp | n co-success | ΔL1 [CI 95%] | Δ số group thay đổi | Δ evaluations |
|---|---|---|---|---|
| sk_dice − dice_filter | 1,007 | +.273 [.225, .323] | +.008 [−.011, .027] | +146 [144, 148] |
| sk_dice − dice_random_m | 1,044 | +.163 [.112, .217] | −.182 [−.213, −.151] | +0.2 [−0.5, 0.8] |

### Diễn giải (đã chỉnh theo review của tác giả)

- Trên I, ước lượng điểm của ΔSVC-primary nhỏ hơn J và dưới δ ở 6/6 cell. Band là inconclusive (5/6) hoặc equivalent (1/6, rf median, nơi cả hai đạt 1.000).
- **Inconclusive không phải equivalence.** Trên I, CI 95% của 5 cell còn vượt quá δ, nên không thể kết luận hai phương pháp tương đương.
- Kết luận chính xác: lợi thế coverage nhỏ của SK-DiCE so với Filtering ở J (khoảng 6 điểm %) **không được replicate nhất quán**. Ngược lại, chi phí evaluation cao hơn (+146) và proximity kém hơn (ΔL1 +.244 ở J, +.273 ở I) **replicate** trên cả hai cohort.
- Cả hai cách dùng knowledge (constructor và filter) đều nâng mạnh semantic-valid coverage so với standard DiCE.
- Cách viết đề xuất cho paper: *"Both knowledge-guided construction and semantic filtering substantially improve semantic-valid coverage over standard DiCE. However, the modest coverage advantage of SK-DiCE over filtering observed in the first cohort was not consistently replicated, while its higher evaluation cost and proximity penalty persisted across both cohorts."*

## 7. Claims sau G6

| Claim | J | I | Trạng thái |
|---|---|---|---|
| DiCE Random tạo OFF-shortcut CF ở mức thực tiễn (E1) | Strong 6/6 | Strong 6/6 | **Replicated** |
| Genetic thấp hơn nhiều (association với KD-tree init) | .015–.040 | .043–.188 | Cùng chiều; trên I cao hơn |
| kNN τ95 không phát hiện shortcut | 6/6 | 6/6 | Replicated |
| SK-DiCE nâng SVC so với base sampler, không mất coverage (E2) | better 6/6 | better 6/6 | Replicated |
| SK-DiCE vs Filtering về SVC | better 5/6, equivalent 1/6 | inconclusive 5/6, equivalent 1/6 | **Không replicate**; inconclusive, không phải equivalence |
| Filtering rẻ hơn và cho CF gần hơn | có | có | Trade-off ổn định |
| SDR_ON | n nhỏ | insufficient 6/6 | Không claim |

## 8. Sai khác và limitations

- **Không có deviation mới.**
- `g6_analyze.py` ban đầu đọc encoding "nan" thành NaN khi merge J với I: `E2_J_vs_I.csv` thiếu 6 dòng và `E1_J_vs_I.csv` để trống nhãn. Lỗi đã sửa ở `6495c89`, rồi chạy lại `g6_analyze` (19 giây). Số liệu và quyết định không đổi.
- Sau review: `g6_analyze` đọc CSV với `keep_default_na=False, na_values=[""]`, để nhãn "nan" được giữ nguyên thay vì đổi mọi giá trị thiếu thành "nan". `g6_query_keys` xác định model theo metadata trong từng record và đếm số record có metadata không khớp tên file hoặc thư mục generator (`metadata_mismatch`).
- RF trên I chỉ có 88 query (65 người) mỗi encoding, nên CI rộng.
- Cách hiểu "cùng chiều" cho mức Partial: dice_random SDR_OFF est ≥ ρ. Ở đây không cần dùng, vì đã đạt Replicated.
- I là cycle độc lập nhất, chưa từng dùng trong exploratory (00, đầu file).

## 9. Files (`reports/g6/`)

- **Tóm tắt và kiểm tra:** `g6_summary.json`, `query_keys_{J,I}.{csv,json}`, `model_metrics.csv`, `queries.csv`.
- **Kết quả trên I:** `cells_I.csv`, `E2_I.csv`, `secondary_I.csv`, `cosuccess_I.csv`.
- **So sánh với J:** `E1_J_vs_I.csv`, `E2_J_vs_I.csv`.
- **G3 trên I:** `g3_I/` (E1, SDR, kNN, mechanism, P1, taxonomy).

## 10. Quyết định đề xuất

**G6: Replicated.** Theo 03 §G6, mọi mức đều cho phép sang G7, và mức này quyết định cách viết paper. Dừng ở đây để tác giả review trước khi chuẩn bị manuscript.
