# Bước 0 — Kết quả DC theo corner

Testbench: tb_rohm_device, vdecRO180PDK, Spectre APS. M1 là nmos18, M0 là pmos18, cùng W/L = 1 µm/180 nm và VBS = 0 V. VDS của NMOS là +50 mV và VDS của PMOS là −50 mV. Biến VGS quét 0–1 V, bước 10 mV, tương ứng VGS của NMOS và VSG của PMOS. Xem [bảng thông số TT](buoc-0-nmos-pmos-tt.md).

| Corner | Section NMOS / PMOS | Nhiệt độ | NMOS: độ lớn dòng qua V0 tại dcOp, VGS = 250 mV | NMOS: độ lớn dòng cực đại qua V0 khi quét | PMOS: /M0/D tại VSG = 250 mV | PMOS: /M0/D tại VSG = 1 V |
|---|---|---:|---:|---:|---:|---:|
| SS | NS / PS | −40 °C | 4,551 pA | 36,98 µA | −1,2372 pA | −5,9052 µA |
| TT | NT / PT | 27 °C | 1,515 nA | 36,22 µA | −657,86 pA | −7,0246 µA |
| FF | NF / PF | 125 °C | 104,2 nA | 33,63 µA | −65,997 nA | −8,1658 µA |

Nguồn NMOS: log Spectre ngày 10/12/2026. Nguồn PMOS: marker ViVA ngày 12/12/2026; màu đỏ SS, vàng TT, xanh lá FF (nhiệt độ theo xác nhận của người chạy). Nhãn riêng SS ghi NS, PS, temperature=-40; nhãn FF hiển thị PF và NF. Đọc TT ngày 10/12/2026 chính xác hơn ở hai điểm: −657,857 pA và −7,02462 µA. Ba lần chạy log trước đó đều hoàn tất với 0 lỗi, 12 cảnh báo và 5 thông báo mỗi lần.

Ghi chú cập nhật: marker SS mới tại 250 mV là −1,2372 pA, thay cho giá trị −92,5002 pA của ảnh ngày 10/12/2026 chưa xác nhận được nhiệt độ tại chính đồ thị. Ảnh cũ cũng ghi −125,37 pA tại 260 mV. Không dùng hai mốc cũ làm kết quả SS / −40 °C. Log từ lần chạy mới ngày 12/12 chưa được cung cấp.
