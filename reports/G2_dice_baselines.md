# G2: Standard DiCE benchmark (cycle J)

**Ngày:** 2026-12-15. **Protocol:** v1.0, kèm DEVIATIONS #2 (stall guard) và #3 (bỏ GeCo/G2a).
**Code:** commit `a729232`. **Outputs:** commit `791f17f`. Chạy trên máy tác giả (i5-1335U, 12 luồng, power profile `performance`).

## 0. Kết luận

**Đề xuất: Engineering GO cho G2.** Cả 5 điều kiện ở 03 §G2 đều đạt. Không có runtime error, không có run `stalled_after_cap`, không có unverified output.
G2a (GeCo) **không chạy** vì tác giả quyết định bỏ trước mọi kết quả CF (DEVIATIONS #3).
Các số ở §4 chỉ là research note; **không diễn giải trước G3**.

## 1. Đã làm gì

1. **Row-level G1 check** (`audit/g1_rowlevel_compare.py`, reader pyreadstat, không import `sk_dice`): `all_match = true`.
   - J_full 5,083/5,083; J_paq_only 5,097/5,097; I_full 5,402/5,402; I_paq_only 5,420/5,420.
   - 0 SEQN chỉ có ở một bên, 0 SEQN trùng, 0 lệch label, 0 lệch `SMK_STATUS`.
2. **Train 30 model J** (2 classifier × 3 encoding × 5 seed), split stratified 70/30 theo seed. RF và XGB đúng tham số đã freeze, không tune.
3. **Freeze query IDs** trước khi sinh CF.
   - File `reports/g2/queries.csv`, sha256 `f515e55e1ba4333030a7557d1fcc6fbf23dcb683b4e58f026f979e64cf080edf`.
   - `g2_generate.py` từ chối chạy nếu config hoặc queries đổi so với manifest.
4. **BudgetLedger** (`src/sk_dice/ledger.py`) và 4 generator (`src/sk_dice/generators.py`): `dice_random`, `dice_genetic`, `dice_random_m`, `dice_filter`.
   - Có 14 test mới (`tests/test_ledger.py`, `tests/test_generators.py`). Tổng cộng 64/64 test pass.
5. **Smoke run:** seed 42, 10 query/cell, 240 run, 0% lỗi. Sau đó full run.

## 2. Lệnh chạy lại

```bash
python -m pytest -q
.venv-audit/bin/python audit/g1_rowlevel_compare.py --raw data/raw --processed data/processed --out reports/g1_audit
python scripts/g2_train.py --cycle J --processed data/processed --out outputs/g2
python scripts/g2_generate.py --run outputs/g2/J --workers 12 --smoke && python scripts/g2_summarize.py --run outputs/g2/J --smoke
python scripts/g2_generate.py --run outputs/g2/J --workers 12 && python scripts/g2_summarize.py --run outputs/g2/J
```

Full run gồm 444 task và 9,120 query-run, chạy trong 9 phút 17 giây với 12 worker.

## 3. Engineering GO (03 §G2)

| # | Điều kiện | Kết quả |
|---|---|---|
| 1 | 30 model, AUROC ≥ 0.65 | ✅ min 0.724 (xgb zero), max 0.764 |
| 2 | 4 generator chạy trên mọi query; lỗi runtime < 1% | ✅ 2,280/2,280 query mỗi generator có status `ok`; 0 error, 0 stalled |
| 3 | BudgetLedger có unit test (đếm đúng, cắt ở B, filter không đếm, không exception, unverified bị loại, incumbent khớp tính tay) | ✅ `tests/test_ledger.py`; báo `used`, `exhausted`, `unverified_outputs` cho mọi run |
| 4 | Query IDs freeze trước khi sinh CF | ✅ sha256 lưu trong manifest, được kiểm tra trước khi generate |
| 5 | Smoke trước full | ✅ |

**Model** (5 seed mỗi ô; test n = 1,525):

| clf × encoding | AUROC mean [min, max] | AUPRC mean | n dự đoán positive / seed |
|---|---|---|---|
| rf median | .756 [.750, .764] | .446 | 59–85 |
| rf nan | .750 [.740, .759] | | |
| rf zero | .752 [.746, .758] | .435 | 53–85 |
| xgb median | .738 [.728, .745] | .417 | 150–165 |
| xgb nan | .740 [.729, .748] | | |
| xgb zero | .739 [.724, .750] | .418 | 151–176 |

**Query** (positive dưới cả 3 encoding, trần 200):
- RF có 38, 54, 59, 51 và 49 query (seed 42–46), tổng 251.
- XGB có 97–105 query mỗi seed, tổng 509.
- Không cell nào chạm trần 200, nên mọi query eligible đều được dùng.
- Số query của RF ít hơn vì RF dự đoán ít positive ở threshold 0.5. Điều này đúng định nghĩa ở 00 §6.2. CI của các cell RF sẽ rộng hơn (ghi ở limitations).

## 4. Research note (sơ bộ, chưa diễn giải)

Denominator:
- Coverage, SVC: mọi query (n = 2,280 mỗi generator; 251 hoặc 509 mỗi cell).
- Violation, SDR_OFF prelim: query có primary CF.

SDR_OFF prelim là primary CF được dự đoán lại dưới `off_mask`. Đây là evaluation-time, không tính vào ledger.

| Generator | Coverage | SVC-primary | SVC-any | Violation (primary) | SDR_OFF prelim | used mean (max) | exhausted |
|---|---|---|---|---|---|---|---|
| dice_random | 1.000 | .315 | .441 | .685 | .597 | 218 (613) | 0 |
| dice_genetic | .865 | .747 | .816 | .136 | .024 | 409 (1600) | .135 |
| dice_random_m | 1.000 | .314 | .440 | .686 | .598 | 210 (605) | 0 |
| dice_filter | .943 | .943 | .943 | 0 (theo thiết kế) | 0 | 62.5 (263) | 0 |

**SDR_OFF prelim theo cell:**
- dice_random: .517 (xgb median) đến .777 (rf nan).
- dice_genetic: .015 đến .040.

Bảng đầy đủ ở `reports/g2/summary_by_cell.csv`.

**Loại violation của primary CF** (DOM-only / OFF-only / ON-only / mixed / consistent):
- random: 7 / 1,491 / 44 / 19 / 719
- genetic: 0 / 58 / 172 / 39 / 1,704
- random_m: 7 / 1,493 / 44 / 19 / 717
- filter: 0 / 0 / 0 / 0 / 2,149

**Ghi chú kỹ thuật (không phải diễn giải):**
- `dice_random` và `dice_random_m` gần như trùng nhau. Điều này đúng thiết kế matched search: cùng sampler và seed, chỉ khác post-hoc sparsity. Hiệu post-hoc là SVC +0.001 và khoảng 8 evaluation/query.
- `dice_genetic` cạn budget ở 13.5% query. Mọi output của nó đều đã được xác minh qua log (0 unverified). Chi phí setup KD-tree là 3,558 dòng train mỗi model, được báo riêng và không tính vào `used`.
- `dice_filter` có violation = 0 là do thiết kế, không phải bằng chứng superiority (AGENTS §1.7). Mỗi query bị reject trung bình 748 candidate, không tốn evaluation.

## 5. Sai khác so với protocol / exploratory

- **DEVIATIONS #2** (chờ tác giả duyệt): thêm non-termination guard sau cap, và định danh state ở độ chính xác 1e-4. Ở G2, guard **không kích hoạt lần nào** (0 run stalled).
- **DEVIATIONS #3:** bỏ GeCo/G2a, budget curves cho GeCo và so sánh `sk_dice − geco`.
- **Chi tiết implementation (không đổi định nghĩa):**
  - DiCE nhận mọi feature canonical dưới dạng continuous, kèm precision (BMI 0.1, còn lại integer), nên `SMK_STATUS` được lấy mẫu trong {0, 1, 2} là các giá trị train quan sát được, gồm cả ⊥.
  - Trường hợp DiCE 0.12 raise "No counterfactuals found" được ghi là no-CF (status ok), không tính là lỗi.
- Exploratory (`clinical-cf-semantics`) không được tái sử dụng: không dùng lại output, model hay query.

## 6. Limitations / blocker

- Cell RF chỉ có 251 query (khoảng 50/seed), nên CI ở G3 sẽ rộng hơn cell XGB.
- Không có blocker cho G3.

## 7. Files

- `reports/g2/`: `model_metrics.csv`, `queries.csv`, `manifest.json` (git, data/config sha, pip freeze), `summary_by_cell.csv`, `summary_by_generator.csv`, `status_counts.csv`, `violation_types.csv`, cùng các bản `smoke_*`.
- `reports/g1_audit/rowlevel_compare.json`.
- Trên máy tác giả (không commit): `outputs/g2/J/` gồm models, logs của `dice_random` và `dice_genetic` (dùng cho mechanism metrics ở G3), và `primary_cfs.csv.gz`.

## 8. Quyết định đề xuất

**GO G2** (engineering). Dừng tại đây để tác giả review. **Chưa sang G3** khi chưa có phê duyệt.
