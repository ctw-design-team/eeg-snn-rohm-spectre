# bias18_v02 — Xác minh DC và khởi động trên Cadence Spectre

**15/12/2026 · Stage A · Schematic pre-layout**

Theo bảng kết quả lab ADE XL `Interactive.4`, **startup đạt 5/5 góc**. Ba góc TT, SS, FF đạt **9/9 chỉ tiêu DC** trong ±5%. SF và FS còn sai lệch DC khi chưa trim. Phạm vi xác minh giới hạn ở khối bias và kích thích dưới đây. DRC, LVS, PEX và kiểm chứng LIF tích hợp nằm ngoài kết quả này.

## Cấu hình

- DUT `tai_eeg_snn:bias18_v02` và testbench `tai_eeg_snn:tb_bias18_v02`.
- Cadence Virtuoso / Spectre, ADE XL, `Interactive.4`, 0 simulation errors. Bộ góc dùng `bu40n1.mdl` và `bu40n1.skw` (chỉ ghi tên).
- `VDD_SRC` (`analogLib/vpwl`) tăng từ 0 V đến `vdd` trong 1 µs. Transient dừng tại 60 µs, maxstep 50 ns.
- Đã đảo lại đúng nhãn dây `VW_MIN` và `VW_MAX` trong testbench.

## Điểm làm việc DC

Giữ nguyên dấu dòng của ADE. Hai bảng dưới dùng cùng thứ tự góc.

| Góc | VDD (V) | T (°C) | PBIAS (V) | VW_MIN (V) | VW_MAX (V) | I_DD (µA) | Kết quả |
|---|---:|---:|---:|---:|---:|---:|---|
| TT | 1.80 | 27 | 1.338 | 1.164 | 1.354 | 14.30 | DC + Startup PASS |
| SS | 1.62 | −40 | 1.037 | 0.8852 | 1.063 | 13.88 | DC + Startup PASS |
| FF | 1.98 | 125 | 1.665 | 1.460 | 1.664 | 14.41 | DC + Startup PASS |
| SF | 1.80 | 27 | 1.403 | 1.236 | 1.420 | 15.42 | Startup PASS, DC chưa trim |
| FS | 1.80 | 27 | 1.274 | 1.092 | 1.288 | 13.22 | Startup PASS, DC chưa trim |

## Đối chiếu DC và transient

Dòng tính bằng nA, điện áp tính bằng mV. Trong ngoặc là sai lệch tuyệt đối theo % so với DC, riêng VREF ghi chênh lệch có dấu theo mV.

| Góc | I_550 DC | I550_55u | I_5 DC | I5_55u | VREF DC | VREF_55u | VLEAK DC | VLEAK_40u |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TT | −577.0 | −576.7 (0.05%) | 5.053 | 5.053 (0.00%) | 664.3 | 664.5 (+0.2) | 316.5 | 316.5 (0.00%) |
| SS | −560.5 | −560.7 (0.04%) | 4.920 | 4.920 (0.00%) | 647.3 | 647.4 (+0.1) | 448.3 | 448.3 (0.00%) |
| FF | −573.6 | −573.7 (0.02%) | 5.048 | 5.048 (0.00%) | 659.0 | 658.9 (−0.1) | 160.9 | 160.9 (0.00%) |
| SF | −619.3 | −619.7 (0.06%) | 5.392 | 5.394 (0.04%) | 712.5 | 713.0 (+0.5) | 371.1 | 371.1 (0.00%) |
| FS | −536.7 | −536.6 (0.02%) | 4.730 | 4.730 (0.00%) | 618.1 | 618.3 (+0.2) | 262.0 | 262.0 (0.00%) |

## Kết luận và bước tiếp theo

- **DC** đã chạy 5 góc. So với mục tiêu độ lớn dòng 550 nA, 5 nA và VREF 650 mV, TT/SS/FF đạt 9/9. SF vượt ±5% ở cả ba chỉ tiêu. FS có I_5 thấp hơn mục tiêu 5.4%.
- **Startup** không kẹt ở nghiệm dòng 0 trên cả 5 góc. VLEAK tại 40 µs lệch 0.00% so với DC theo số hiển thị ở từng góc. Kết quả đáp ứng điều kiện về VLEAK để nhả `RST_EXT` tại 40 µs với ramp đã thử. Cần kiểm tra thao tác nhả reset trên mạch ghép.
- Tại 55 µs, sai lệch của I550, I5 và VREF so với DC đều ≤ 0.07% khi làm tròn đến hai chữ số thập phân. Lớn nhất là VREF tại SF, 0.5 / 712.5 × 100 ≈ 0.0702% theo số hiển thị.
- Đang dựng và chạy `tb_lif18_5func` ghép `bias18_v02` với `lif18_v02` trên Cadence Spectre để đo FWHM xung và kiểm chứng L1–L5.
