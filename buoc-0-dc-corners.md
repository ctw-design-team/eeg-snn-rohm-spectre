# Bước 0 — Kết quả DC theo corner

Testbench: tb_rohm_device, vdecRO180PDK, Spectre APS. M1 là nmos18, M0 là pmos18, cùng W/L = 1 µm/180 nm và VBS = 0 V. VDS của NMOS là +50 mV và VDS của PMOS là −50 mV. Biến VGS quét 0–1 V, bước 10 mV, tương ứng VGS của NMOS và VSG của PMOS. Xem [bảng thông số TT](buoc-0-nmos-pmos-tt.md).

| Corner | Section NMOS / PMOS | Nhiệt độ theo log | NMOS: độ lớn dòng qua V0 tại dcOp, VGS = 250 mV | NMOS: độ lớn dòng cực đại qua V0 khi quét | PMOS: /M0/D tại VSG = 250 mV, marker ViVA |
|---|---|---:|---:|---:|---:|
| SS | NS / PS | −40 °C | 4,551 pA | 36,98 µA | −92,5002 pA |
| TT | NT / PT | 27 °C | 1,515 nA | 36,22 µA | −657,857 pA |
| FF | NF / PF theo cấu hình C1 | 125 °C | 104,2 nA | 33,63 µA | Chưa có marker |

Ở TT, marker /M0/D tại VSG = 1 V là −7,02462 µA. Ảnh ViVA SS cũng ghi −125,37 pA tại 260 mV. Điểm dùng để so sánh ở bảng trên là 250 mV.

Ba lần chạy đều hoàn tất với 0 lỗi, 12 cảnh báo và 5 thông báo mỗi lần theo log Spectre. Tên section SS và TT đã được đối chiếu trên nhãn ViVA. Nhiệt độ 125 °C đã được xác nhận trong log, còn nhãn ViVA của FF chưa được đối chiếu.
