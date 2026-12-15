# Estimated computational requirements và timeline — v1.0-rc2

Ước lượng dựa trên runtime thực đo trong `clinical-cf-semantics` (CPU 10 worker, Windows, Python 3.12; `reports/03`, `05`, `08`). Đây là ước lượng để lập kế hoạch, không phải tiêu chí.

## 1. Kích thước thực nghiệm

| Thành phần | Số lượng |
|---|---|
| Cycles | 2 (J dev, I replication) |
| Models | 2 classifier × 3 encoding × 5 seed × 2 cycle = **60** (mỗi model vài giây) |
| Queries / (cycle, classifier, seed) | RF ≈ 60, XGB ≈ 110 (theo J cũ; cap 200) → ≈ 850 query-seed / encoding / cycle |
| Query-cells / generator config / cycle | ≈ 850 × 3 encoding ≈ **2,550** |

Generator configs:

| Cycle | Configs | Số |
|---|---|---|
| J | `dice_random`, `dice_genetic`, `dice_random_m`, `dice_filter`, `sk_dice`, `geco` @ B=1600 | 6 |
| J | Ablation `sk_dice_k1`, `sk_dice_k12` | 2 |
| J | Sensitivity DiCE Genetic mutation vá | 1 |
| J | Budget curves B ∈ {100, 400} × {`dice_random_m`, `dice_filter`, `sk_dice`, `geco`} | 8 |
| I | 6 generator chính @ B=1600 | 6 |

Tổng ≈ 17 × 2,550 + 6 × 2,550 ≈ **58,700 query-runs**.

## 2. Thời gian

| Generator | Runtime / query (repo cũ hoặc ước lượng) | Query-runs | CPU-giờ |
|---|---|---|---|
| DiCE Random (+ matched, filter, SK-DiCE cùng base sampler) | 0.07–0.17 s (đo) ; SK-DiCE/filter ước 0.1–0.3 s | ≈ 38,000 | 1–3.5 |
| DiCE Genetic (cả bản vá) | 0.17–0.5 s (đo) + setup KD-tree / model | ≈ 7,650 | 0.5–1 |
| GeCo (Julia ↔ Python callback) | **chưa đo**; ước 1–10 s | ≈ 12,750 | 3.5–35 |
| Diagnostic re-prediction (off_mask, on_literal, clip), kNN (+ 4 sensitivity) | ms / CF | mọi primary CF | < 1 |
| Bootstrap (B = 2000, theo participant) + permutation (10,000) | — | ≈ 100 contrast | < 1 |

- **Không tính GeCo:** ≈ 2–5 CPU-giờ → **< 1 giờ wall** với 10 worker.
- **GeCo:** 3.5–35 CPU-giờ → 0.5–4 giờ wall với 10 worker. Tiêu chí F5 (trung vị ≤ 10 s/query) giữ GeCo trong mức này. Nếu GeCo chậm hơn, giảm số cấu hình budget curve của GeCo (ghi deviation) trước khi giảm query.
- **Tổng dự kiến:** ≈ 1–5 giờ wall cho toàn bộ experiment, không cần GPU.

## 3. Bộ nhớ và lưu trữ

- RAM: < 8 GB (train ≈ 3,600 dòng × 22 feature; DiCE xử lý từng query).
- Disk: < 3 GB (ledger logs cho incumbent và candidate-level analysis, CF states, candidate logs của DiCE Random B=1600 trên J cho phân tích candidate-level, models joblib, bảng tổng hợp). Raw XPT không commit.

## 4. Môi trường (pin ở G1)

- Python 3.12 venv riêng; `numpy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, xgboost 3.1.3, dice-ml 0.12` (giống `requirements-gate3.txt` của repo cũ, đã chứng minh tương thích; dice-ml 0.12 vẫn là bản mới nhất trên PyPI ngày 2026-12-15). Thêm `scipy, pyyaml, pytest, matplotlib`.
- Julia: phiên bản đầu tiên chạy được Manifest của GeCo.jl ở G2a (ghi version); cầu nối `PyCall` hoặc `juliacall` (chọn ở G2a, ghi lại).
- Ghi `pip freeze`, Julia `Manifest.toml`, git hash, data SHA256 vào mỗi run.

## 5. Timeline 12 ngày (bám gates)

| Ngày | Gate | Việc chính | Rủi ro thời gian |
|---|---|---|---|
| D1 | G0 | Duyệt protocol, tag | Thấp |
| D2–D3 | G1 | Data I/J, rule registry, SMQ audit S1–S5, tests | Trung bình: SMQ S2 (SMD641 = 0) |
| D4–D5 | G2 + G2a | Models, DiCE baselines J; **GeCo feasibility (timebox 1 ngày)** | **Cao:** GeCo Manifest 2021 |
| D6 | G3 | Shortcut identification, kNN | Thấp (port từ repo cũ) |
| D7 | G4 | SK-DiCE (subclass DiCE random, group sampling, group sparsity) | Trung bình |
| D8–D9 | G5 | Comparative + ablation + budget curves + sensitivity | Trung bình |
| D10 | G6 | Replication I | Thấp nếu G1 đã chuẩn bị I |
| D11–D12 | G7 | Manuscript | Cao: thời gian viết |

Buffer: không có buffer riêng. Nếu G2a vượt timebox → fallback GeCo-style ngay, không kéo dài.
