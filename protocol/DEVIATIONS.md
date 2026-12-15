# Deviations log

Ghi mọi thay đổi so với `protocol-v1.0` sau khi tag. Mỗi mục: ngày, mục protocol, thay đổi, lý do, **trước/sau khi xem kết quả liên quan**, ảnh hưởng tới claim, người duyệt.

| # | Ngày | Mục | Thay đổi | Lý do | Trước/sau kết quả | Ảnh hưởng | Duyệt |
|---|---|---|---|---|---|---|---|
| 0 | 2026-12-15 | Freeze | Protocol v1.0 frozen tại commit `6c495335cb9f477dc179da7097987d1664327228`, tag `protocol-v1.0` (tag tạo từ máy tác giả vì môi trường cloud không push được tag) | Ghi hash | Trước mọi kết quả G1 | Không | Stephen (final review) |
| 1 | 2026-12-15 | G1 loader (bug fix, không đổi định nghĩa) | `pandas.read_sas` đọc giá trị 0 của XPT thành ≈5.4e-79; loader đưa \|x\| < 1e-70 về 0 | Lần chạy G1 đầu bỏ sót DBP = 0, SMD641 = 0, PAD680 = 0 | Phát hiện khi xem output G1 lần 1; sửa trước khi đánh giá G1 | Không đổi protocol; label và S2 được tính lại | (bug fix, ghi nhận) |
