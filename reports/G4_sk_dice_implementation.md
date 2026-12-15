# G4: SK-DiCE implementation (cycle J, smoke)

**Ngày:** 2026-12-15. **Code:** `f642ea1`. **Outputs:** `5a062a3` (`reports/g4/`). Tác giả duyệt chạy G4 lúc 14:31 ("GO G4").

## 0. Kết luận

**Đề xuất: Engineering GO cho G4.** Cả 6 điều kiện ở 03 §G4 đều đạt. Không có thay đổi protocol, config, classifier, query hay budget.

## 1. Đã làm gì

- `sk_dice` = `dice_random_m` (matched configuration: cùng sampler DiCE Random 0.12, cùng train range, cùng seed `seed·10^6 + SEQN`, post-hoc tắt) cộng thêm **knowledge map T** (00 §6.3) áp vào từng candidate thô `x̃` **trước** BudgetLedger. Code ở `src/sk_dice/generators.py`, class `KnowledgeMap`.
- T xử lý theo thứ tự cha → con, với recursive activation:
  1. Child không active → đặt ⊥ (K1).
  2. Child active nhưng bằng ⊥ → lấy mẫu lại (K2).
  3. Child active nhưng ngoài D_c → lấy mẫu lại (K3).
- Phân phối lấy mẫu lại là sampler của DiCE (số nguyên đều trên train range) bị giới hạn vào D_c ∩ range; `SMK_STATUS` lấy đều trên {1, 2}. T dùng RNG stream riêng của query, không đụng RNG toàn cục của DiCE, và được memoise theo `x̃`.
- T không đổi parent, root (SMQ020) và feature tự do.
- CF trả về là `T(x̃)`, chính là state đã được evaluate và ghi vào log.
- **Ablation:** `sk_dice_k1` (chỉ K1), `sk_dice_k12` (K1 + K2).
- Có 8 test mới (`tests/test_sk_dice.py`); tổng cộng 77/77 pass.
- Thêm `scripts/g4_check.py` để chạy các kiểm tra trên model thật.

## 2. Lệnh chạy lại

```bash
python -m pytest -q
python scripts/g4_check.py --run outputs/g2/J --record-hashes
python scripts/g2_generate.py --run outputs/g2/J --smoke --workers 12 --generators sk_dice sk_dice_k1 sk_dice_k12
python scripts/g4_check.py --run outputs/g2/J --verify --out reports/g4
```

## 3. Engineering GO (03 §G4)

| # | Điều kiện | Kết quả |
|---|---|---|
| 1 | 100% CF của `sk_dice` thoả K1–K3 trên smoke | ✅ 12,300 candidate đã evaluate: 0 vi phạm; 240 output đã xác minh: 0 vi phạm |
| 2 | Classifier không đổi (hash trước = sau, không retrain) | ✅ 30/30 hash giống nhau |
| 3 | Matched configuration: cùng range, `features_to_vary`, post-hoc tắt, **cùng chuỗi candidate thô**; T không đổi parent/root/free; T(x) = x trên V | ✅ unit test và kiểm tra trên 6 model thật (cùng raw stream với `dice_random_m`) |
| 4 | Deterministic | ✅ chạy lại 12 query cho output và log giống hệt |
| 5 | Budget qua BudgetLedger | ✅ `used`, `exhausted`, `unverified_outputs` được báo; 0 unverified |
| 6 | Ablation vi phạm đúng loại rule | ✅ k1: chỉ K2/K3 (2,235/12,500 candidate); k12: chỉ K3 (15/12,300); không có vi phạm K1 |

## 4. Smoke (seed 42, 10 query/cell, 60 query/generator; chỉ là kiểm tra, không diễn giải)

| Generator | Coverage | SVC-primary | SVC-any | Violation | used mean |
|---|---|---|---|---|---|
| sk_dice | 1.000 | 1.000 | 1.000 | 0 (by construction) | 205.0 |
| sk_dice_k12 | 1.000 | 1.000 | 1.000 | 0 | 205.0 |
| sk_dice_k1 | 1.000 | .850 | .950 | .150 | 208.3 |
| dice_random_m | 1.000 | .283 | .400 | .717 | — |
| dice_filter | .933 | .933 | .933 | 0 | — |

- Violation = 0 của `sk_dice` là theo thiết kế, **không** phải bằng chứng superiority (AGENTS §1.7).
- RQ2 (E2) chỉ được đánh giá ở G5 với full run, CI đồng thời và band δ.
- Theo review của tác giả, `dice_filter` là baseline mạnh và phải được so sánh trực tiếp ở G5.

## 5. Sai khác / limitations

- **Không có deviation mới.**
- Chi tiết implementation: nếu train range không chạm D_c thì T lấy mẫu trong D_c. Trường hợp này không xảy ra với dữ liệu J: train max của mọi child đều nằm trong D_c.
- Chuẩn bị cho G5: các diagnostic matched search (00 §6.3) cần log candidate của `dice_random_m` và `dice_filter`, mà ở G2 không lưu log cho hai generator này. G5 sẽ chạy lại hai generator đó với log trong cùng cấu hình. Vì deterministic nên kết quả chính giống G2.

## 6. Files

- `reports/g4/g4_checks.json`, `reports/g4/g4_smoke_validity.csv`, `reports/g4/smoke_summary_by_generator.csv`.
- `outputs/g2/J/models_sha256.json` (trên máy tác giả).

## 7. Quyết định đề xuất

**GO G4** (engineering). Dừng để tác giả review; **chưa bắt đầu G5**.
