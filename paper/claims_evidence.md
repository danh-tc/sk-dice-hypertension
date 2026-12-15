# Claims–evidence matrix (G7)

**Mục đích:** mỗi claim trong abstract, contributions và discussion phải trỏ tới một bảng hoặc file có denominator và CI (03 §G7, điều kiện 1).

**Trạng thái:**
- **Replicated:** đạt trên J và I.
- **J only:** chỉ đạt trên J; I không đánh giá.
- **Not replicated:** đạt trên J nhưng không đạt trên I.
- **Descriptive:** chỉ mô tả, không có tiêu chí.

**Ký hiệu cycle:**
- J = NHANES 2017–2018 (n = 5,083; 760 query mỗi encoding).
- I = NHANES 2015–2016 (n = 5,402; 348 query).

**Quy ước CI:**
- "CI đồng thời" là Bonferroni 99.17% cho 6 cell.
- Mọi bootstrap đều theo participant, B = 2000.

## A. RQ1: semantic shortcut (contribution chính)

| # | Claim (cách viết trong paper) | Bằng chứng J | Bằng chứng I | Trạng thái | Nguồn |
|---|---|---|---|---|---|
| A0 | Diagnostic encodings (off_mask, on_literal) cho prediction giống hệt encoding gốc trên mọi factual record (P1) | 30/30 model, max \|Δp\| = 0 | 30/30 model, max \|Δp\| = 0 | **Replicated** (60/60) | `reports/g3/p1_check.csv`; `reports/g6/g3_I/p1_check.csv` |
| A1 | Với DiCE Random, phần lớn CF prediction-valid mất desired class khi trạng thái OFF-inconsistent được thay bằng structural N/A (SDR_OFF) | .517–.777; cận dưới CI đồng thời ≥ .457, 6/6 cell | .550–.773; cận dưới ≥ .459, 6/6 cell | **Replicated** (frozen G3 rule: Strong trên cả hai cycle) | `reports/g3/E1_sdr_off.csv`; `reports/g6/E1_J_vs_I.csv` |
| A2 | Shortcut xảy ra dưới cả ba encoding; không chỉ do median imputation | zero .540–.693; median .517–.582; nan .607–.777 | zero .565–.716; median .550–.705; nan .592–.773 | **Replicated** | như A1 |
| A3 | Encoding thay đổi mức độ: nan > zero (paired) | nan − zero: +.084 [.007, .159] (rf), +.067 [.011, .122] (xgb) | chưa tính contrast trên I | **J only**: chỉ viết là "on the development cycle" | `reports/g3/secondary_contrasts.csv` |
| A4 | DiCE Genetic có SDR_OFF thấp hơn nhiều so với Random. Chỉ là association (KD-tree init, số evaluation, cách chọn output khác nhau), không causal | .015–.040 | .043–.188 (rf nan .188 [.049, .338]) | **Replicated về chiều**; trên I mức cao hơn | `reports/g3/E1_sdr_off.csv`; `reports/g6/g3_I/E1_sdr_off.csv` |
| A5 | Với genetic có mutation đã vá, SDR_OFF vẫn thấp | .015–.056 | không chạy (03 §G6) | **J only**, sensitivity | `reports/g5/sens_genetic_patched.csv` |
| A6 | Đa số OFF-only candidate đạt desired class sẽ mất nó khi masking (candidate level) | .847–.908 | chưa báo | **J only**, descriptive | `reports/g3/mechanism_candidate_flip.csv` |
| A7 | Ở đa số query OFF-dependent, candidate log của chính DiCE đã có CF semantic-valid gần hơn hẳn (canonical L1). Shortcut không phải cái giá để đạt proximity | .553–.770 | .601–.855 | **Replicated** | `reports/g3/mechanism_shortcut_cost.csv`; `reports/g6/g3_I/mechanism_shortcut_cost.csv` |
| A8 | Child value mà shortcut bật lên không phải giá trị nhỏ nhất (trung vị theo đơn vị) | days 2–4; minutes 121–221; SMD650 11–15 | có trong file | J (I có số, chưa đưa vào text) | như A7 |
| A9 | kNN plausibility (Gower, k = 5, τ95) bỏ sót phần lớn shortcut CF, dù xếp hạng chúng xa hơn | recall@τ95 .000–.192; AUROC .63–.94 | recall .000–.124; AUROC .595–.951 | **Replicated** (giới hạn ở cấu hình này; k = 1 → partial ở 2 cell nan trên cả hai cycle) | `reports/g3/knn_detection.csv`; `reports/g6/g3_I/knn_detection.csv` |
| A10 | ON-shortcut và DOM-shortcut không đáng kể hoặc thiếu n | ON-only n < 30 ở 6/8 cell; SDR_DOM = 0 | ON-only 0–2 (insufficient 6/6); DOM 0 | **Không claim** | `sdr_by_cell.csv` (J, I) |
| A11 | Post-hoc sparsity mặc định của DiCE không tạo thêm shortcut | Δ 0 đến ±.002, equivalent | Δ −.004 đến +.004, equivalent | **Replicated** | `reports/g5/secondary_contrasts.csv`; `reports/g6/secondary_I.csv` |

## B. RQ2: knowledge-guided mitigation (công cụ kiểm chứng cơ chế, không phải method mới)

| # | Claim | Bằng chứng J | Bằng chứng I | Trạng thái | Nguồn |
|---|---|---|---|---|---|
| B1 | Cùng base sampler, cùng budget: SK-DiCE nâng SVC-primary so với DiCE Random matched (E2) | +.617 đến +.829; cận dưới CI đồng thời ≥ .553; better 6/6 | +.627 đến +.818; cận dưới ≥ .539; better 6/6 | **Replicated** | `reports/g5/E2.csv`; `reports/g6/E2_I.csv` |
| B2 | Không mất coverage | ΔCoverage 0 [0, 0], 6/6 | 0, 6/6 | **Replicated** | như B1 |
| B3 | SVC-primary = 1 của SK-DiCE là **by construction**, không phải bằng chứng superiority | — | — | Phải viết trong paper | AGENTS.md §1.7 |
| B4 | Cả constructor (SK-DiCE) lẫn filter đều nâng mạnh SVC so với standard DiCE | filter .931–.976; random .171–.383 | filter .954–1.000; random .182–.373 | **Replicated**, descriptive | `cells.csv` (J), `cells_I.csv` |
| B5 | SK-DiCE có lợi thế coverage nhỏ so với Filtering | +.057 [.042, .073] pooled, better 5/6 (CI 95%) | +.035 [.022, .052] pooled; inconclusive 5/6, equivalent 1/6 | **Not replicated**; **không** viết là equivalence | `reports/g5/secondary_contrasts.csv`; `reports/g6/secondary_I.csv` |
| B6 | Filtering rẻ hơn về model evaluation | Δused +146 [144, 148] | +146 [144, 148] | **Replicated** | `cosuccess_*` |
| B7 | CF của Filtering gần hơn (proximity penalty của SK-DiCE) | ΔL1 +.244 [.212, .276] | +.273 [.225, .323] | **Replicated** | `cosuccess_*` |
| B8 | So với random_m, SK-DiCE đổi ít group hơn nhưng L1 lớn hơn | groups −.196; L1 +.158 | groups −.182; L1 +.163 | **Replicated** | `cosuccess_*` |
| B9 | K2 (active child bị đặt ⊥) đóng góp phần lớn gain; K3 gần như không đóng góp | sk − k1 +.055 đến +.247 (better 6/6); sk − k12 0 đến +.014 (equivalent 6/6) | không chạy | **J only** | `reports/g5/secondary_contrasts.csv` |
| B10 | Budget: chỉ B = 100 ràng buộc; ở B = 100 SK ≈ Filter (equivalent) | B100 +.017 [.001, .034]; B400 = B1600 | không chạy | **J only** | `reports/g5/budget_curves_pooled.csv` |
| B11 | Phân phối candidate T#Q khác Q\|V: child value lớn hơn, unique share thấp hơn | PAD615 trung vị 235 so với 150 (filter); unique .274 so với .402 | không chạy | **J only**, descriptive | `reports/g5/distribution_diagnostics.csv` |
| B12 | E2 vững với hai sensitivity cohort và K3_obs | nopreg better 6/6 (.583–.802); dbp0keep better 6/6 (.625–.809); K3_obs trùng | không chạy | **J only** | `reports/g5/sens_*` |

## C. Không được claim

- SK-DiCE là method mới, "first", hay state-of-the-art (01 §3).
- SK-DiCE vượt Filtering về mặt thống kê. B5 không replicate. Inconclusive cũng không phải equivalence.
- SK-DiCE tiết kiệm budget hơn Filtering. Thực tế ngược lại (B6).
- Search strategy *gây ra* khác biệt giữa Random và Genetic (A4 chỉ là association).
- Clinical feasibility hay actionability. Semantic validity chỉ là record consistency theo skip pattern của CDC codebook.
- So sánh thực nghiệm với GeCo. GeCo đã bỏ trước thực nghiệm (DEVIATIONS #3); chỉ so sánh ở mức khái niệm.
- kNN không phát hiện được shortcut nói chung. A9 chỉ áp dụng cho cấu hình đã kiểm chứng.
- Bằng chứng trên J là "mù". Protocol được thiết kế khi đã biết kết quả exploratory trên J; I là kiểm định độc lập nhất.

## D. Limitations bắt buộc (03 §G7, điều kiện 4) và vị trí trong manuscript

| Limitation | Vị trí |
|---|---|
| Label là measured BP: không tính medication, không survey weights | §6 Limitations |
| Chỉ tree model (RF, XGBoost) | §6 |
| Chỉ DiCE (Random, Genetic). Không có thực nghiệm GeCo (DEVIATIONS #3) | §6 |
| Record consistency ≠ clinical feasibility | §2, §6 |
| off_mask / on_literal là các intervention cụ thể; không chứng minh mọi cách sửa đều thất bại | §3, §6 |
| Bug mutation của DiCE 0.12; vai trò KD-tree init chỉ là association | §4, §6 |
| Quy ước NaN mismatch trong kNN | §6 |
| GeCo dùng search domain khác DiCE | §5 |
| Protocol được định hướng bởi exploratory evidence trên J | §3, §6 |
| RF trên I chỉ có 88 query (65 người) mỗi encoding, nên CI rộng | §5, §6 |
