# G1 — Independent audit

**Ngày:** 2026-12-15. **Phạm vi:** xác minh G1 trước khi đầu tư compute cho G2/G2a. Đây không phải gate mới, không đổi protocol, không mở rộng scope.
**Thời gian:** khoảng 45 phút, trong timebox 2 giờ.
**Code audit:** `audit/g1_independent_audit.py` (commit `c9cc94d`).
- Script chỉ import `argparse, json, struct, sys, pathlib, numpy, pandas, pyreadstat` và **không import `sk_dice`**.
- Reader là **pyreadstat 1.3.8**, thay cho `pandas.read_sas`.
- Rule được mã hoá lại theo kiểu khác pipeline: lọc trên dữ liệu thô theo dạng hợp lệ của skip pattern, không dùng sentinel 0 hay activation.
- Chạy trên máy tác giả trong venv riêng `.venv-audit`. Output nằm ở `reports/g1_audit/audit_summary.json` (commit `22aa2d1`).

## 0. Kết luận

**Khớp toàn bộ, nên GO G2/G2a theo decision rule.** Không có sai lệch nào cần giải thích. Hạng mục "rule registry vs CDC codebook" là đối chiếu thủ công với tài liệu (§5); không tìm thấy rule nào lệch codebook.

## 1. Cohort

| Hạng mục | Expected | Audit (pyreadstat, code độc lập) | Kết quả |
|---|---|---|---|
| Cohort J (full) | 5,083 / 1,176 | 5,083 / 1,176 | ✅ |
| Cohort I (full) | 5,402 / 1,023 | 5,402 / 1,023 | ✅ |
| PAQ-only theo quy tắc cũ (J) | 5,111 / 1,189 | 5,111 / 1,189 | ✅ |
| PAQ-only theo quy tắc cũ (I) | (pipeline: 5,433 / 1,029) | 5,433 / 1,029 | ✅ |
| PAQ-only theo quy tắc mới | J 5,097 / 1,181; I 5,420 / 1,027 | giống | ✅ |

Số loại theo khối: J có age 0, BP/BMI/PAD680 404, PAQ 32, SMQ 14; I có age 1,009, BP/BMI/PAD680 288, PAQ 27, SMQ 18. Mỗi khối khớp với tổng cộng dồn trong exclusion log của pipeline.

## 2. SMQ never / former / current

| | Expected | Audit | |
|---|---|---|---|
| J | 3,032 / 1,172 / 879 | 3,032 / 1,172 / 879 | ✅ |
| I | 3,222 / 1,195 / 985 | 3,222 / 1,195 / 985 | ✅ |
| SMD650 N/A share | J .8271, I .8177 | J .8271, I .8177 | ✅ |

## 3. Structural N/A theo dependency group (cohort full)

| | VIG_WORK | MOD_WORK | TRANSPORT | VIG_REC | MOD_REC | |
|---|---|---|---|---|---|---|
| J | .7551 | .5725 | .7531 | .7476 | .5937 | ✅ khớp G1 |
| I | .7929 | .6185 | .7736 | .7403 | .5872 | ✅ khớp G1 |

## 4. Semantic consistency (rule độc lập)

| Cohort | Hợp lệ / tổng | |
|---|---|---|
| J full | 5,083 / 5,083 | ✅ |
| J PAQ-only | 5,097 / 5,097 | ✅ |
| I full | 5,402 / 5,402 | ✅ |
| I PAQ-only | 5,420 / 5,420 | ✅ |

## 5. Rule registry vs CDC codebook (đối chiếu trực tiếp)

**Giới hạn:** đây là đối chiếu **thủ công**. Từng rule trong `configs/rule_registry_v1.csv` được so với nội dung codebook CDC đã đọc ngày 2026-12-15 (PAQ_J, PAQ_I, SMQ_J, SMQ_I). Script audit **không** parse HTML codebook. Bằng chứng định lượng đi kèm là: dữ liệu thật thoả 100% các rule mã hoá lại (§4), và skip pattern trong cross-tab (G1 §4.4) chỉ có 3 (J) và 1 (I) dòng lệch, đều là current smoker thiếu SMD650 và đều đã bị loại.

| Rule (registry) | Codebook (J và I) | Khớp |
|---|---|---|
| `g.PARENT_DOMAIN`: parent ∈ {0,1} | PAQ605/620/635/650/665: 1 Yes, 2 No, 7 Refused, 9 Don't know. 7/9 là unknown → loại | ✅ |
| `g.K1_DAYS/MINS`: parent = 0 ⇒ days, minutes = N/A | "2 No → Skip to" item kế tiếp (PAQ620, PAQ635, PAQ650, PAQ665, PAD680) | ✅ |
| `g.K2_DAYS/MINS`: parent = 1 ⇒ có giá trị | Days và minutes chỉ hỏi khi parent = Yes; 77/99/7777/9999 là unknown → loại | ✅ |
| `g.K3_DAYS`: days ∈ int[1,7] | "Hard edit: 1 to 7 days" | ✅ |
| `g.K3_MINS`: minutes ∈ int[10,1439] | "Hard edits block under 10 minutes and 24 hours or more" | ✅ |
| `PAD680.DOMAIN`: [0,1439] | "Hard edit blocks 24 hours or more"; range 0–1320 (J), 0–1380 (I); 7777/9999 là mã đặc biệt | ✅ |
| Ghi chú data processing | Người báo hoạt động ≥ 24 h/ngày bị CDC đặt PAD6xx = missing (ordinary missing, không phải structural) → bị loại, không coi là N/A | ✅ |
| `SMOKING.ROOT_DOMAIN`: SMQ020 ∈ {0,1} | SMQ020: 1 Yes, 2 No, 7, 9 (I có 2 Refused, 9 Don't know → loại) | ✅ |
| `SMOKING.K1_STATUS`: SMQ020 = 0 ⇒ SMK_STATUS = N/A | "2 No / 7 / 9 → Skip to SMQ890 (J) / SMQ925 (I)", tức hết block cigarette | ✅ |
| `SMOKING.K2_STATUS`, `K3_STATUS`: SMQ020 = 1 ⇒ SMK_STATUS ∈ {1,2} | SMQ040 hỏi khi SMQ020 = 1: 1 Every day, 2 Some days, 3 Not at all; map 3 → former, 1/2 → current | ✅ |
| `SMOKING.K1_SMD650`: không phải current ⇒ SMD650 = N/A | SMQ040 = 3 → các mục cho người đã bỏ (SMQ050Q/U, SMD057); SMQ040 = 1 → SMQ078 rồi tới SMD641/SMD650; SMQ040 = 2 → SMD641. Dữ liệu: former 0 dòng có SMD650 (J, I) | ✅ |
| `SMOKING.K2_SMD650`: current ⇒ SMD650 có giá trị | Đúng cho người có SMD641 ≥ 1. **Ngoại lệ đã xử lý (S2):** current smoker có SMD641 = 0 không có SMD650 (J 9, I 11). Protocol loại những người này thay vì mở rộng rule | ✅ (có ngoại lệ đã freeze) |
| `SMOKING.K3_SMD650`: SMD650 ∈ int[1,95] | "Hard edit 1–95"; 1 = one or less, 95 = 95 or more; 777/999 là unknown | ✅ |
| Target age | PAQ_J và SMQ (adult) từ 18; PAQ_I từ 12 → cohort ≥ 18 | ✅ |

## 6. XPT zero handling (xác minh độc lập)

- Một double IBM bằng 0 là 8 byte `0x00`. Decoder tham chiếu (cài lại trong script audit) giải ra `0.0`, còn hàm decode nội bộ của pandas giải ra **`5.397605346934028e-79`**. Bug nằm ở pandas, không phải ở dữ liệu.
- pyreadstat đọc ra 0 chính xác. Trên 12 cột protocol dùng, số ô "tiny" của pandas **trùng khớp** với số ô bằng 0 của pyreadstat, và **0 ô** lệch quá 1e-9 giữa hai reader:

| | BPXDI1 | BPXDI2 | BPXDI3 | BPXDI4 | SMD641 | PAD680 |
|---|---|---|---|---|---|---|
| J | 134 | 124 | 127 | 9 | 38 | 3 |
| I | 58 | 66 | 77 | 8 | 51 | 2 |

→ Cách xử lý của pipeline (|x| < 1e-70 → 0, deviation #1) cho kết quả giống hệt một reader độc lập.

## 7. Decision

| Hạng mục | Kết quả |
|---|---|
| Cohort J, Cohort I, PAQ-only reference | Khớp |
| SMQ never / former / current | Khớp |
| Structural N/A | Khớp |
| Semantic consistency | 100% ở cả 4 cohort |
| XPT zero handling | Bug và cách xử lý được xác minh độc lập |
| Rule registry vs CDC codebook | Khớp (đối chiếu thủ công; ngoại lệ S2 đã được freeze trong protocol) |

**→ GO G2/G2a.**
