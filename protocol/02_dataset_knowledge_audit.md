# Dataset and knowledge audit (pre-G1, từ codebook) — v1.0

Ngày: 2026-12-15. Audit này dựa trên **codebook CDC** (đọc trực tiếp các trang `.htm`), chưa trên dữ liệu thô. G1 phải xác nhận lại trên XPT (03 §G1); mọi khác biệt ghi vào `DEVIATIONS.md`.

Codebook đã đọc:
- 2017–2018: PAQ_J, SMQ_J, ALQ_J, BPX_J — `https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/<FILE>.htm`
- 2015–2016: PAQ_I, SMQ_I, ALQ_I, BPX_I — `https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/<FILE>.htm`

## 1. Kết luận

| Nhóm | Skip pattern rõ ràng | Ổn định giữa I và J | Quyết định |
|---|---|---|---|
| **PAQ** (GPAQ, 5 group) | Có: parent 2/7/9 → skip days, minutes | Có (tên biến, mã, skip giống nhau); khác target age và range quan sát | **Giữ** (main) |
| **SMQ** (cigarette) | Có: SMQ020 = No → skip; SMQ040 = 3 → skip block hiện tại | Có: tên biến và mã giống nhau từ 2003–2004; SMQ_I ghi rõ | **Chọn làm nhóm bổ sung** (điều kiện G1, S1–S6) |
| **ALQ** (alcohol) | Có trong từng cycle | **Không:** instrument thiết kế lại năm 2017–2018 | **Loại** |

Chỉ chọn **tối đa một** nhóm bổ sung; SMQ được chọn. ALQ **không** phải fallback nếu SMQ bị HOLD (lúc đó dùng PAQ-only).

## 2. PAQ (Physical Activity, GPAQ)

### 2.1 Cấu trúc (giống nhau ở I và J)

| Group | Parent | Days | Minutes |
|---|---|---|---|
| VIG_WORK | PAQ605 | PAQ610 | PAD615 |
| MOD_WORK | PAQ620 | PAQ625 | PAD630 |
| TRANSPORT | PAQ635 | PAQ640 | PAD645 |
| VIG_REC | PAQ650 | PAQ655 | PAD660 |
| MOD_REC | PAQ665 | PAQ670 | PAD675 |

- Parent: 1 Yes, 2 No, 7 Refused, 9 Don't know. **2/7/9 → skip** sang group sau. Chỉ `2` là structural N/A; `7/9` là unknown (loại).
- Days: 1–7 (hard edit), 77 Refused, 99 Don't know.
- Minutes: hard edit **< 10 phút** và **≥ 24 giờ**; soft edit > 4 giờ; 7777 Refused, 9999 Don't know.
- PAD680 (sedentary): không thuộc group; hard edit ≥ 24 giờ; 7777/9999 là mã đặc biệt.
- **Data processing (cả hai cycle):** người báo tổng hoạt động ≥ 24 giờ/ngày bị đặt PAD615…PAD680 = missing → **ordinary missing**, không phải structural.

### 2.2 Khác biệt giữa cycles (phải xử lý)

| Mục | 2017–2018 (J) | 2015–2016 (I) | Xử lý |
|---|---|---|---|
| Target age | 18–150 | **12–150** | Cohort ≥ 18 ở cả hai |
| Range quan sát PAD615 / 630 / 645 / 660 / 675 | 10–840 / 10–840 / 10–660 / 10–480 / 10–540 | 10–840 / **10–990** / **10–1200** / 10–480 / **10–600** | K3 dùng **hard edit** [10, 1439], không dùng max quan sát (02 §3.3) |
| PAD680 range | 0–1320 | 0–1380 | Domain rule PAD680 ∈ [0, 1439] |
| Ghi chú skip của PAQ670 | không có skip | không có skip | Không ảnh hưởng (days hỏi khi PAQ665 = 1) |

Ghi chú: J đếm structural N/A (parent = No) trên toàn file 18+: 4461 / 3412 / 4417 / 4422 / 3548 cho 5 group. Trong cohort J của repo cũ (n = 5111): 3862 / 2925 / 3853 / 3822 / 3038 — structural N/A là đa số ở mọi group.

## 3. Knowledge rules

### 3.1 PAQ rules (mỗi group g)
- `g.K1`: `p_g = 0 ⇒ days_g = ⊥ ∧ minutes_g = ⊥`.
- `g.K2`: `p_g = 1 ⇒ days_g ≠ ⊥ ∧ minutes_g ≠ ⊥`.
- `g.K3_DAYS`: `p_g = 1 ⇒ days_g ∈ {1,…,7}` (integer).
- `g.K3_MINS`: `p_g = 1 ⇒ minutes_g ∈ [10, 1439]` (integer).

### 3.2 SMQ rules (chuỗi lồng; canonical `SMK_STATUS ∈ {0 = ⊥, 1 = former, 2 = current}`; xem §4.3)
Activation đệ quy: `a(SMK_STATUS) = [SMQ020 = 1]`; `a(SMD650) = [SMK_STATUS = 2] ∧ a(SMK_STATUS) = [SMQ020 = 1 ∧ SMK_STATUS = 2]`.
Mỗi child có đủ K1/K2/K3 theo activation của nó (không có rule chồng chéo):
- `SMOKING.K1_STATUS`: `¬a(SMK_STATUS) ⇒ SMK_STATUS = ⊥`.
- `SMOKING.K2_STATUS`: `a(SMK_STATUS) ⇒ SMK_STATUS ≠ ⊥`.
- `SMOKING.K3_STATUS`: `a(SMK_STATUS) ⇒ SMK_STATUS ∈ {1, 2}`.
- `SMOKING.K1_SMD650`: `¬a(SMD650) ⇒ SMD650 = ⊥` — bao gồm never smoker (`SMQ020 = 0`), former smoker (`SMK_STATUS = 1`) **và** trường hợp ancestor ở N/A (`SMQ020 = 1, SMK_STATUS = ⊥`: SMD650 là descendant inactive).
- `SMOKING.K2_SMD650`: `a(SMD650) ⇒ SMD650 ≠ ⊥`.
- `SMOKING.K3_SMD650`: `a(SMD650) ⇒ SMD650 ∈ [1, 95]` (integer; 1 = "one or less", 95 = "95 or more").
- `SMOKING.ROOT_DOMAIN`: `SMQ020 ∈ {0, 1}`.

Ví dụ: `SMQ020 = 1, SMK_STATUS = ⊥, SMD650 = 10` vi phạm `K2_STATUS` (ON-inc) và `K1_SMD650` (OFF-inc) → loại `mixed`.

### 3.3 Chọn domain cho K3: hard edit thay vì range quan sát
- Repo cũ dùng max quan sát của J (480–840) làm K3. Max quan sát **khác nhau giữa cycles** (I lên tới 1200) và không phải quy tắc của instrument, nên dùng cho replication sẽ tạo vi phạm giả.
- Protocol này: **K3 = hard edit của instrument** (minutes [10, 1439]; days 1–7; cigs 1–95). Max quan sát của từng cycle chỉ được báo cáo, và dùng làm **sensitivity** (`K3_obs`) ở G3.
- Search range của generator (feature range) vẫn là min/max của train — đó là cấu hình generator, không phải rule.

## 4. SMQ (Smoking — Cigarette Use)

### 4.1 Cấu trúc từ codebook

| Biến | Câu hỏi | Target | Mã | Skip |
|---|---|---|---|---|
| SMQ020 | Đã hút ≥ 100 điếu trong đời | 18+ | 1 Yes, 2 No, 7, 9 | 2/7/9 → hết block cigarette (J: SMQ890; I: SMQ925) |
| SMQ040 | Hiện có hút không | 18+ | 1 Every day, 2 Some days, 3 Not at all, 7, 9 | 1 → SMQ078; 2 → SMD641; 3 → câu hỏi former smoker (SMQ050Q/U, SMD057) |
| SMD641 | Số ngày hút trong 30 ngày qua | 12+ (adult: hỏi người hút hiện tại) | 0–30, 77, 99 | — |
| SMD650 | Số điếu trung bình/ngày (trong các ngày có hút, 30 ngày qua) | 12+ (adult: người hút hiện tại) | 1 (≤1), 2–60, 95 (≥95), 777, 999 | — |

Số liệu codebook (adult, CAPI tại nhà):

| | J | I |
|---|---|---|
| SMQ020 Yes / No / Refused / DK | 2359 / 3497 / 0 / 0 | 2422 / 3559 / 2 / 9 |
| SMQ040 Every day / Some days / Not at all | 805 / 216 / 1338 | 832 / 268 / 1322 |
| SMD650 có giá trị (mọi tuổi) | 1019 | 1107 |

- Tên biến và mã của SMQ020, SMQ040, SMD641, SMD650 **giống nhau** ở mọi cycle từ 2003–2004 (appendix SMQ_I).
- I có post-collection edit: 28 người đổi "some days" → "every day" dựa trên SMD641. Không ảnh hưởng `SMK_STATUS` (cả hai đều là current = 2).

### 4.2 Lý do chọn SMQ
1. Skip pattern **lồng hai tầng** (SMQ020 → SMQ040 → SMD650), khác cấu trúc của PAQ → kiểm tra finding không chỉ đúng với physical activity.
2. Parent gốc SMQ020 là **lịch sử trọn đời → immutable** trong CF. Đây là tương phản có giá trị: với PAQ, parent có thể đổi; với SMQ, một never-smoker chỉ có thể đạt CF hợp lệ nếu child giữ ⊥. Mọi giá trị child gán cho never-smoker là vi phạm `K1_STATUS` / `K1_SMD650`.
3. Ổn định giữa cycles → replication không cần harmonization.
4. Structural N/A chiếm đa số (≈ 60% never-smoker; thêm former smoker ở SMD650).

### 4.3 Biểu diễn đã freeze (rc2, theo review rc1)
Bản rc1 dùng `SMK_NOW` nhị phân, trong đó `0` vừa là former smoker vừa (sau encoding) có thể trùng với N/A. rc2 dùng canonical **không nhập nhằng**:

| Trạng thái thật | SMQ020 | SMK_STATUS | SMD650 |
|---|---|---|---|
| Never smoker | 0 | 0 (⊥) | 0 (⊥) |
| Former smoker (SMQ040 = 3) | 1 | 1 | 0 (⊥) |
| Current smoker (SMQ040 ∈ {1, 2}) | 1 | 2 | 1–95 |

- `SMQ020`: immutable (đã duyệt).
- `SMK_STATUS`: categorical, mutable khi SMQ020 = 1. Gộp every day / some days thành current (không cần cho câu hỏi skip pattern).
- `SMD650`: numeric, mutable.
- **Model input** (00 §3.3): `SMK_STATUS` → 2 cột one-hot `SMK_FORMER, SMK_CURRENT`.
  - `zero`: ⊥ → `(0,0)`, khác cả former `(1,0)` và current `(0,1)` → không nhập nhằng trong encoded space.
  - `median`: ⊥ → one-hot của mode hợp lệ trên train (vd. former) → nhập nhằng **do encoding** (đúng đối tượng của RQ1b, tương tự median minutes).
  - `nan`: ⊥ → `(NaN, NaN)`.
  - Literal cho `on_literal`: `(0,0)` (trùng `zero` ⇒ ON-shortcut not identifiable dưới Zero, giống PAQ).
- Distance: đổi `SMK_STATUS` tốn 1 (canonical L1); thuộc action group SMOKING.

### 4.4 Rủi ro SMQ phải kiểm tra ở G1 (tiêu chí S1–S6, 03 §G1)
- **S1:** Cross-tab SMQ020 × SMQ040 × SMD650 trên XPT xác nhận skip; số dòng mâu thuẫn không giải thích được ≤ 1% cohort.
- **S2:** Người hút hiện tại có **SMD641 = 0** (some days nhưng không hút trong 30 ngày) — SMD650 có bị skip không? Nếu có: đây là structural N/A thứ ba trong ON. Quy tắc freeze: những dòng đó bị **loại** khỏi cohort (ghi số lượng); không mở rộng rule. Nếu > 2% cohort → HOLD SMQ.
- **S3:** Structural N/A của SMD650 trong cohort nằm trong [20%, 95%] (đủ biến thiên và đủ trường hợp ON).
- **S4:** Mã, tên biến, skip giống nhau giữa I và J trên dữ liệu thật.
- **S5:** Thêm SMQ không làm cohort giảm > 5% so với PAQ-only (thiếu SMQ ngoài skip là ordinary missing → loại).

- **S6 (correctness, rc2):** encoder và diagnostic (`child`, `off_mask`, `on_literal`) cho chuỗi lồng qua test enumeration 18 trạng thái `SMQ020 × SMK_STATUS × SMD650` ở cả ba encoding, đúng tính chất P1–P3 (00 §3.3); validator gán đúng rule cho mọi trạng thái.

Nếu bất kỳ S1–S6 thất bại: **HOLD SMQ**, chạy PAQ-only (19 feature), ghi deviation. Không thay bằng ALQ.

## 5. ALQ (Alcohol) — lý do loại

Theo ghi chú "changes from 2015–2016" trong ALQ_J:
- ALQ101 (≥12 drinks trong 1 năm) và ALQ110 (≥12 drinks trong đời) **bị bỏ**; ALQ111 (ever had a drink) **mới thêm** → parent gốc của skip pattern **khác nhau** giữa hai cycles.
- ALQ120Q/U (tần suất uống, số liên tục + đơn vị) → **ALQ121** (danh mục 0–10); ALQ141Q/U → **ALQ142** (danh mục) → child đổi từ continuous sang ordinal.
- ALQ160 → ALQ170, đổi wording và chuyển sang dietary interview.

→ Không thể định nghĩa cùng một tập rule K1–K3 và cùng feature cho I và J mà không harmonize (dễ bị reviewer bắt lỗi, và phá điều kiện "independent cycle replication với cùng pipeline"). **Loại ALQ.**

## 6. Label, exclusion, leakage (freeze)

### 6.1 Label
- `BPX_J` / `BPX_I`: đo bằng **auscultation** (codebook mô tả nghe tiếng Korotkoff bằng Y-stethoscope); 3 lần đo liên tiếp, lần 4 chỉ khi một lần bị gián đoạn (J: 556 người có lần 4; I: 324). **Không dùng BPXO** (oscillometric).
- `y = 1` ⇔ mean(BPXSY1–4 có giá trị) ≥ 140 **hoặc** mean(BPXDI1–4 có giá trị, > 0) ≥ 90.
- **DBP = 0**: codebook cho phép; coi là thiếu cho lần đo đó. Báo số lần đo và số người bị ảnh hưởng ở G1. Sensitivity: giữ DBP = 0 trong mean.
- Không dùng BPQ (thuốc, chẩn đoán tự báo) cho label hay feature. Không survey weights (limitation: kết quả không phải ước lượng prevalence quần thể).

### 6.2 Exclusion (theo thứ tự; báo số dòng bị loại ở mỗi bước, cho mỗi cycle)
1. Inner join DEMO ∩ BPX ∩ BMX ∩ PAQ (∩ SMQ nếu dùng) theo SEQN.
2. RIDAGEYR < 18.
3. Không có SBP hợp lệ; không có DBP hợp lệ (> 0).
4. BMXBMI missing.
5. PAD680 missing / 7777 / 9999.
6. Với mỗi group PAQ: parent 7/9/missing; parent = 1 mà days hoặc minutes là 77/99/7777/9999/missing; vi phạm hard edit (out-of-range) → loại (ghi riêng).
7. SMQ (nếu dùng): SMQ020 7/9/missing; SMQ020 = 1 mà SMQ040 7/9/missing; SMQ040 ∈ {1,2} mà SMD650 777/999/missing; quy tắc S2.
8. Phụ nữ mang thai: **không loại** (đã duyệt ở review rc1); báo số RIDEXPRG = 1; sensitivity loại họ ở G5.

Không loại theo outcome, theo prediction hay theo kết quả CF. Sau G1 mọi factual row phải thoả 100% rule.

### 6.3 Leakage
- Feature bị cấm: mọi biến BPX*, BPXO*, BPQ*, RXQ*, cũng như lab biomarkers (không cần cho task).
- Fit median, range, mode, kNN reference trên **train split** của từng seed; test chỉ dùng cho đánh giá và query.
- Query lấy từ test; không xem kết quả CF trước khi freeze query IDs.

## 7. Dự kiến cohort (để lập kế hoạch, không phải tiêu chí)
- J: repo cũ n = 5111 (PAQ-only), prevalence 23.3% (1189). Thêm SMQ: dự kiến giảm < 2% (SMQ adult hầu như đầy đủ cho người có PAQ).
- I: chưa có dữ liệu thô; SMQ_I có 5992 người 18+ phỏng vấn tại nhà (SMAQUEX2 = 1), so với 5856 người 18+ trong PAQ_J → dự kiến n ≈ 5000–5300 sau exclusion (cần xác nhận ở G1).
- Common positive queries/seed (theo repo cũ, J): RF ≈ 60, XGB ≈ 110. Con số thật sẽ được báo ở G2.
