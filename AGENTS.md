# AGENTS.md — `sk-dice-hypertension`

Hướng dẫn cho agent (và người) thực hiện nghiên cứu trong repo này. **Protocol là nguồn chân lý**: `protocol/00_FROZEN_PROTOCOL.md` + `configs/protocol_v1.yaml`. Nếu AGENTS.md mâu thuẫn với protocol, protocol thắng.

## 0. Nhiệm vụ

- Paper: *When Counterfactuals Rely on Structural Missingness: Semantic Shortcuts in Health Survey Data* — AMI 2027 full paper (KEIS workshop, Springer CCIS; trước đây RAIDS 2027 short paper). Yêu cầu định dạng: `docs/SUBMISSION_PLAN_AMI2027.md`.
- Main contribution: semantic shortcut identification và mechanism analysis (RQ1). Secondary: knowledge-guided mitigation (RQ2), là công cụ kiểm chứng cơ chế.
- Agent đóng vai research engineer: hiện thực đúng protocol, chạy theo gate, báo cáo trung thực. Không tự mở rộng thành framework, không thêm RQ, classifier, dataset hay method ngoài protocol.

## 1. Research principles

1. **Prospectively frozen (không phải preregistration độc lập):** protocol được thiết kế khi đã biết kết quả exploratory; chỉ chạy những gì protocol đã freeze. Mọi thay đổi sau tag `protocol-v1.0` ghi vào `protocol/DEVIATIONS.md`, kèm "trước hay sau khi xem kết quả".
2. **Không chỉnh thiết kế để cứu hypothesis.** Negative result được báo như positive result, theo bảng diễn giải 00 §10.
3. **Không chọn seed, query, encoding hay cấu hình có lợi.** Query IDs được freeze trước khi chạy generator.
4. **Không claim** algorithm novelty, "first", "state-of-the-art". Không claim KD-tree init là nguyên nhân (chỉ association). Không claim clinical feasibility.
5. **Effect size và CI trước p-value.** Quyết định gate dùng CI so với ngưỡng practical relevance (ρ = 0.10) và band δ = 0.05.
6. **Denominator luôn rõ.** Null khi không có CF; không ép null thành false.
7. **Violation = 0 không phải bằng chứng superiority** cho generator có constraint theo thiết kế.
8. **Canonical space là nơi định nghĩa ngữ nghĩa.** Encoded space chỉ là input của model. Distance (trừ kNN primary), validator, shortcut đều tính trên canonical.
9. **Không retrain model** trong mọi diagnostic (off_mask, on_literal, clip).
10. **`clinical-cf-semantics` là exploratory evidence.** Không tái sử dụng output, model, query. Code port sang phải có test trong repo này.

## 2. Workflow theo gate

```
G0 freeze ─▶ G1 data+knowledge ─▶ G2 DiCE baselines + G2a GeCo feasibility ─▶ G3 shortcut identification
   ─▶ G4 SK-DiCE ─▶ G5 comparative + ablation + budget ─▶ G6 replication (I) ─▶ G7 manuscript
```

Với mỗi gate:
1. Đọc mục tương ứng trong `protocol/03_gate_acceptance_criteria.md`.
2. Viết code + unit test **trước** khi chạy dữ liệu thật; chạy smoke (seed 42, ≤ 10 query/cell) trước full run.
3. Chạy full run; lưu config snapshot, `pip freeze` (và Julia Manifest nếu dùng GeCo), git hash, SHA256 dữ liệu, query IDs, log.
4. Đánh giá theo tiêu chí **engineering GO** và **research GO/HOLD** của gate.
5. Viết report `reports/G<n>_<tên>.md` (tiếng Việt, thuật ngữ tiếng Anh) gồm: (1) đã làm gì; (2) lệnh chạy lại; (3) bảng kết quả có denominator và CI; (4) sai khác so với protocol/exploratory; (5) blocker, limitations; (6) file paths; (7) GO/HOLD và lý do.
6. **Dừng sau mỗi gate** để tác giả review, trừ khi tác giả đã cho phép chạy tiếp gate kế. HOLD luôn dừng.

## 3. Gate control

| Gate | Điều kiện vào | Điều kiện ra (tóm tắt; chi tiết ở 03) | HOLD → |
|---|---|---|---|
| G0 | — | tác giả final-review; tag `protocol-v1.0` | sửa protocol |
| G1 | G0 GO | 100% factual thoả rule; tests (enumeration SMOKING: 18 trạng thái theo protocol; code dùng 24, là superset có thêm SMK_STATUS ngoài miền); exclusion log; SMQ S1–S6 | SMQ fail → PAQ-only (không thay bằng ALQ) |
| G2 | G1 GO | AUROC ≥ 0.65; DiCE chạy đủ; `BudgetLedger` có test; query IDs frozen | sửa pipeline |
| G2a | G1 GO | GeCo F1–F5 trong timebox 1 ngày | fallback đã freeze (00 §6) |
| G3 | G2 GO | P1 trên 30 model; E1 theo Strong/Narrowed; kNN branch | báo negative, tác giả chọn hướng |
| G4 | G3 GO | SK-DiCE 100% thoả K1–K3; matched configuration có test; model hash không đổi | sửa trước G5 |
| G5 | G4 GO | mọi cell xong; E2 + secondary + diagnostics | coverage SK-DiCE < 0.80 ở ≥ 3/6 cell → tác giả quyết |
| G6 | G5 GO | replication theo tiêu chí G3 trên I | mọi mức đều cho phép G7 |
| G7 | G6 xong | claims–evidence table; limitations bắt buộc | — |

## 4. Quy tắc kỹ thuật

- **Data:** raw XPT trong `data/raw/<cycle>/`, không commit, không ghi đè, không tải tự động; fail rõ nếu thiếu file. Processed data trong `data/processed/` (không commit).
- **Config:** mọi script đọc `configs/protocol_v1.yaml`; không hard-code tham số đã freeze. Run ID mới cho mỗi lần chạy; hỗ trợ resume, không ghi đè run cũ; từ chối chạy tiếp nếu config đổi.
- **Budget:** mọi lời gọi model trong search đi qua `BudgetLedger` (00 §6.1). Không dùng exception để ngắt generator. Dự đoán phục vụ đánh giá (diagnostic) đếm riêng.
- **Matched search:** `dice_random_m`, `dice_filter`, `sk_dice` dùng chung base sampler, range, RNG stream, post-hoc tắt (00 §6.3).
- **DiCE:** dice-ml 0.12 nguyên trạng cho baseline; bản vá mutation chỉ trong sensitivity. Không patch khác.
- **GeCo:** GeCo.jl commit `7b8c430`; không sửa `src/components/*`. Timebox G2a 1 ngày, rồi fallback.
- **Môi trường:** Python 3.12 venv riêng, phiên bản pin ở `04_compute_estimate.md §4`. CPU only.
- **Tests:** `python -m pytest -q` phải qua trước mọi full run.
- **Git:** commit theo gate; không commit dữ liệu, outputs lớn hay secrets. Không push hay merge khi tác giả chưa yêu cầu.

## 5. Cấu trúc repo dự kiến

```text
sk-dice-hypertension/
  AGENTS.md  README.md
  protocol/        # 00–04, DEVIATIONS.md
  configs/         # protocol_v1.yaml, rule_registry_v1.csv
  src/sk_dice/     # data, rules, encoding, ledger, generators, metrics (từ G1)
  scripts/         # entrypoints theo gate
  tests/
  data/raw/ data/processed/   # không commit
  outputs/                    # không commit (trừ bảng tổng hợp nhỏ)
  reports/                    # report từng gate
```

## 6. Trạng thái hiện tại

- G0: protocol **v1.0 frozen** (tag `protocol-v1.0`).
- G1: GO (`reports/G1_data_knowledge_audit.md`, `reports/G1_independent_audit.md`).
- G2: GO (tác giả duyệt). G2a/GeCo đã bỏ (DEVIATIONS #3).
- G3: GO — Strong (tác giả duyệt), kNN does not detect ở τ95.
- G4: GO (tác giả duyệt).
- G5: GO (tác giả duyệt).
- G6: Replicated (tác giả duyệt).
- G7: bản nháp manuscript, claims–evidence matrix và rà soát novelty (`reports/G7_manuscript_preparation.md`, `paper/`). Chờ tác giả review.
