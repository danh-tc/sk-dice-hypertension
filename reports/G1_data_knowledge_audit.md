# G1 — Dataset preparation và knowledge extraction: báo cáo GO/HOLD

**Ngày:** 2026-12-15. **Protocol:** v1.0 (tag `protocol-v1.0` → `6c49533`). **Chạy trên:** máy tác giả (Linux Mint 22.3, i5-1335U, 12 thread, Python 3.12.3, venv đúng pin của 04 §4).
**Code:** `b57b230`. **Outputs:** `382f964`, nằm trong `reports/g1/`. Dữ liệu processed ở `data/processed/`, không commit.

## 0. Verdict

**G1: GO (engineering).** **SMOKING: GO.** S1–S6 đều đạt ở cả hai cycle, nên dùng 22 feature canonical (23 cột model input).
Có một deviation dạng bug fix (#1, XPORT zero), không đổi định nghĩa nào trong protocol. Đề xuất chuyển sang G2 sau khi tác giả review báo cáo này.

## 1. Lệnh chạy lại

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/check_protocol.py           # OVERALL: PASS
.venv/bin/python -m pytest -q                        # 50 passed
.venv/bin/python scripts/g1_prepare.py --raw data/raw --out reports/g1
```

## 2. Dữ liệu thô (SHA256 đầy đủ trong `reports/g1/g1_summary.json` và `data/raw/*/SHA256SUMS.txt`)

| File | Rows | SHA256 (16 ký tự đầu) | | File | Rows | SHA256 (16 ký tự đầu) |
|---|---:|---|---|---|---:|---|
| DEMO_J | 9,254 | c0b46e0345ea1940 | | DEMO_I | 9,971 | c9297c6c37ae8f78 |
| BPX_J | 8,704 | f98f1d9a4c18173e | | BPX_I | 9,544 | 45d5c9fa101ccc6d |
| BMX_J | 8,704 | 8d675e42d8826ac9 | | BMX_I | 9,544 | d31da84e14212b4e |
| PAQ_J | 5,856 | 048120aa3a5c8b5c | | PAQ_I | 9,255 | c508dc563a907b2f |
| SMQ_J | 6,724 | 73c3708e540cbf52 | | SMQ_I | 7,001 | 529ce1c407e99dce |

Mọi biến protocol cần đều có ở cả hai cycle (`missing_required_vars` rỗng). PAQ_I có 94 cột, PAQ_J có 17, vì PAQ_I còn chứa các mục cho thanh thiếu niên; tên và mã của 16 biến GPAQ mà protocol dùng thì giống nhau.

## 3. Cohort (full = PAQ + SMOKING)

| | J (2017–18) | I (2015–16) |
|---|---:|---:|
| n | **5,083** | **5,402** |
| Positive (measured high BP) | 1,176 | 1,023 |
| Prevalence | 23.1% | 18.9% |
| Tuổi (mean) | 49.6 | 48.0 |
| Nữ | 51.3% | 51.7% |
| BMI (mean) | 29.7 | 29.4 |
| Phụ nữ mang thai (giữ trong cohort; sensitivity) | 50 | 66 |
| n nếu loại thai phụ (sensitivity) | 5,033 | 5,336 |
| Lần đo DBP = 0 / số người có ≥ 1 lần đo bằng 0 | 90 / 55 | 96 / 55 |
| PAQ-only (19 feature): n / positive | 5,097 / 1,181 | 5,420 / 1,027 |

**Đối chiếu với repo cũ (J):** khi tính như repo cũ (giữ DBP = 0, PAQ-only), cohort là **5,111 / 1,189, khớp chính xác** với reference. Chênh lệch so với PAQ-only mới (−14 người, −8 positive) đến hoàn toàn từ quy tắc DBP = 0 coi là thiếu của protocol v1.0: 14 người không còn DBP hợp lệ nào.

**Ghi chú cho G6:** prevalence của I thấp hơn J 4.2 điểm phần trăm. Đây là đặc điểm của cohort, không phải lỗi. Cần nhắc tới khi diễn giải replication, vì tập query (high-risk) sẽ nhỏ hơn.

### 3.1 Exclusion log (full; mọi bước có loại người)

| Bước | J loại → còn | I loại → còn |
|---|---|---|
| Inner join | — → 5,533 | — → 6,744 |
| Tuổi < 18 | 0 | 1,009 → 5,735 (PAQ_I hỏi từ 12 tuổi) |
| Không có SBP hợp lệ | 283 → 5,250 | 164 → 5,571 |
| Không có DBP hợp lệ (> 0) | 14 → 5,236 | 14 → 5,557 |
| Thiếu BMI | 71 → 5,165 | 56 → 5,501 |
| PAD680 missing / refused-DK | 8 + 28 → 5,129 | 11 + 43 → 5,447 |
| PAQ: parent unknown | 8 | 8 |
| PAQ: days/minutes refused-DK | 24 → 5,097 | 19 → 5,420 |
| PAQ: off-but-child-present, ngoài hard edit | 0 | 0 |
| SMQ020 unknown (7/9) | 0 | 6 → 5,414 |
| **S2** (current smoker, SMD641 = 0, không có SMD650) | 9 → 5,088 | 11 → 5,403 |
| SMD650 refused/DK hoặc missing | 2 + 3 → 5,083 | 0 + 1 → 5,402 |

File chi tiết: `reports/g1/exclusion_log_{J,I}_{full,paq_only}.csv`.

## 4. Knowledge audit

### 4.1 Rule check trên factual rows
| Cohort | Rows | Thoả mọi rule (formal) | Vi phạm theo registry | Vi phạm domain |
|---|---:|---:|---:|---:|
| J full | 5,083 | **5,083 (100%)** | 0 | 0 |
| J PAQ-only | 5,097 | 5,097 (100%) | 0 | 0 |
| I full | 5,402 | **5,402 (100%)** | 0 | 0 |
| I PAQ-only | 5,420 | 5,420 (100%) | 0 | 0 |

### 4.2 Structural N/A (tỉ lệ trong cohort full)
| Group | J | I |
|---|---:|---:|
| VIG_WORK | 75.5% | 79.3% |
| MOD_WORK | 57.3% | 61.9% |
| TRANSPORT | 75.3% | 77.4% |
| VIG_REC | 74.8% | 74.0% |
| MOD_REC | 59.4% | 58.7% |
| SMK_STATUS (never smoker) | 59.6% | 59.6% |
| SMD650 (never + former) | 82.7% | 81.8% |

`SMK_STATUS` 0/1/2 (N/A / former / current): J 3,032 / 1,172 / 879; I 3,222 / 1,195 / 985.

### 4.3 Range quan sát của child (min–max, chỉ để báo cáo; K3 dùng hard edit)
Days: [1, 7] ở mọi group, cả hai cycle. SMD650: [1, 60] ở cả hai cycle. Minutes:

| | PAD615 | PAD630 | PAD645 | PAD660 | PAD675 |
|---|---|---|---|---|---|
| J | 10–840 | 10–840 | 10–660 | 10–480 | 10–540 |
| I | 10–840 | **10–990** | **10–1200** | 10–480 | **10–600** |

Kết quả này xác nhận lựa chọn K3 = hard edit [10, 1439] của protocol: nếu dùng max quan sát của J, các dòng hợp lệ của I sẽ bị tính là vi phạm.

### 4.4 Tiêu chí SMQ S1–S6
| | Tiêu chí | J | I | Kết quả |
|---|---|---|---|---|
| S1 | Skip pattern xác nhận; dòng mâu thuẫn không giải thích được ≤ 1% | 3 / 5,097 (0.06%) | 1 / 5,420 (0.02%) | ✅ |
| S2 | Current smoker có SMD641 = 0 mà không có SMD650 ≤ 2%, loại khỏi cohort | 9 (0.18%) | 11 (0.20%) | ✅ |
| S3 | Structural N/A của SMD650 trong [20%, 95%] | 82.7% | 81.8% | ✅ |
| S4 | Cùng mã giữa hai cycle | SMQ020 {1, 2, 7, 9}, SMQ040 {1, 2, 3} | | ✅ |
| S5 | Cohort giảm ≤ 5% khi thêm SMQ | 0.28% | 0.33% | ✅ |
| S6 | Encoder và diagnostics cho chuỗi lồng đúng (P1–P3, 24 trạng thái × 3 encoding × 3 ν) | tests pass | | ✅ |

Các dòng "unexplained" (3 ở J, 1 ở I) là current smoker thiếu SMD650 và đã bị loại ở bước `SMD650_missing_for_current_smoker`. Cross-tab đầy đủ ở `reports/g1/smq_crosstab_{J,I}.csv`.

## 5. Tests và validation
- `check_protocol.py`: **OVERALL PASS**. YAML đủ key; registry khớp định nghĩa activation đệ quy trên 24 trạng thái SMOKING và 120 trạng thái PAQ.
- `pytest`: **50 passed**, gồm:
  - validator: factual, OFF/ON/DOM, biên, unknown, refused;
  - descendant inactive khi `SMK_STATUS = ⊥`;
  - encoder: P1 identical trên V, P2 chỉ đổi đúng loại trạng thái, P3 Zero not identifiable, ví dụ Median của protocol, enumeration 24 trạng thái SMOKING;
  - median/mode chỉ fit trên train;
  - cohort builder với từng lý do loại;
  - XPORT zero.

## 6. Deviation và sai khác
- **#1 (bug fix):** `pandas.read_sas` đọc số 0 trong file XPT thành ≈ 5.4e-79. Lần chạy đầu vì vậy bỏ sót DBP = 0, SMD641 = 0 (S2) và PAD680 = 0. Loader giờ đưa |x| < 1e-70 về 0, có test riêng. Lỗi được phát hiện khi review output lần 1, và đã sửa trước khi đánh giá gate. Mọi số liệu trong báo cáo này là của lần chạy sau khi sửa.
- Môi trường: dice-ml 0.12 kéo theo lightgbm 4.7.0 và raiutils 0.4.3 (`reports/g1/pip_freeze.txt`). Không ảnh hưởng tới G1.
- Số trạng thái SMOKING: protocol ghi 18, test dùng 24. 24 là superset, có thêm `SMK_STATUS` ngoài miền.

## 7. Limitations ghi nhận ở G1
- Label là measured high BP: không tính thuốc, không dùng survey weights.
- Cohort là mẫu không trọng số, nên prevalence ở đây không phải ước lượng cho quần thể.
- `SMK_STATUS` gộp every day và some days thành current.

## 8. Bước tiếp theo (chờ duyệt)
G2: train 30 model trên J, freeze query IDs, chạy `dice_random`, `dice_genetic`, `dice_random_m` và `dice_filter` với `BudgetLedger`. G2a: kiểm tra feasibility của GeCo, timebox 1 ngày.
