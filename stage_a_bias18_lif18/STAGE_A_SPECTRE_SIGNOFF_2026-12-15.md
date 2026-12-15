# Stage A · Sign-off Cadence Spectre · 15/12/2026

**LOCKED / SPECTRE PASS 5/5 CORNERS** — `bias18_v02` + `lif18_v02`

Theo kết quả ADE XL do nhóm lab cung cấp, mạch ghép đạt L1–L5 ở cả năm góc với tải 100 fF. FWHM xung thứ hai nằm trong khoảng 84.66–105.9 ns. Quyết định khóa áp dụng cho schematic pre-layout và các phép thử dưới đây. DRC, LVS và PEX nằm ngoài phạm vi.

## Cấu hình đã khóa

- Library `tai_eeg_snn`, Cadence Virtuoso / Spectre ADE XL, 0 lỗi mô phỏng. Cấu hình `bu40n1.mdl + bu40n1.skw`, `redefinedparams=warning`.
- TT, SF và FS ở 1.80 V, 27 °C. SS ở 1.62 V, −40 °C. FF ở 1.98 V, 125 °C.

| Tham số | Giá trị giữ nguyên |
|---|---|
| MP_TMR_SRC | `2.40u/2.00u m=2` |
| INV_OUT2 | `1.6u/0.8u` |
| MN_RST_SELF | `1u/0.5u` |
| C_VREF_BUF | 7 pF |

## A. Bias · tb_bias18_v02 · Interactive.4

Nguồn `VDD_SRC` dùng `analogLib/vpwl` tăng từ 0 V đến VDD trong 1 µs. Thời gian tran 60 µs, maxstep 50 ns. Bảng giữ dấu dòng ADE và thứ tự DC / transient của [báo cáo bias](BIAS18_V02_SPECTRE_SIGNOFF_2026-12-15.md).

| Góc | I_550 DC / 55 µs (nA) | I_5 DC / 55 µs (nA) | VREF DC / 55 µs (mV) | VLEAK DC / 40 µs (mV) | PBIAS (V) | VW_MIN / VW_MAX (V) | I_DD (µA) |
|---|---:|---:|---:|---:|---:|---:|---:|
| TT | −577.0 / −576.7 | 5.053 / 5.053 | 664.3 / 664.5 | 316.5 / 316.5 | 1.338 | 1.164 / 1.354 | 14.30 |
| SS | −560.5 / −560.7 | 4.920 / 4.920 | 647.3 / 647.4 | 448.3 / 448.3 | 1.037 | 0.8852 / 1.063 | 13.88 |
| FF | −573.6 / −573.7 | 5.048 / 5.048 | 659.0 / 658.9 | 160.9 / 160.9 | 1.665 | 1.460 / 1.664 | 14.41 |
| SF | −619.3 / −619.7 | 5.392 / 5.394 | 712.5 / 713.0 | 371.1 / 371.1 | 1.403 | 1.236 / 1.420 | 15.42 |
| FS | −536.7 / −536.6 | 4.730 / 4.730 | 618.1 / 618.3 | 262.0 / 262.0 | 1.274 | 1.092 / 1.288 | 13.22 |

- **DC đạt 9/9** tại TT, SS và FF theo dung sai ±5% cho độ lớn I_550, I_5 và VREF. Trong hai góc chưa trim, SF vượt dung sai cả ba chỉ tiêu và FS lệch ở I_5.
- **Startup đạt 5/5**. VLEAK_40u khớp DC với sai lệch 0.00% theo độ chính xác hiển thị. I550_55u, I5_55u và VREF_55u lệch ≤ 0.07% so với DC khi làm tròn đến hai chữ số thập phân. Giá trị lớn nhất ở VREF góc SF, khoảng 0.0702%.

## B. Mạch ghép · tb_lif18_5func · Interactive.7

`bias18_v02` cấp bias cho `lif18_v02`. Thời gian tran 65 µs, C_LOAD = 100 fF.

| Cửa sổ (µs) | Chức năng kiểm tra |
|---|---|
| 40.5–42 | Kiểm tra spike giả sau khởi động |
| 42–48 | Kiểm tra leak dưới ngưỡng với dòng 4 nA |
| 48–58 | Tích phân và phát xung lặp lại với dòng 100 nA |
| 58–60 | Reset ngoài bằng RST_EXT |
| 60–65 | Kiểm tra phục hồi sau reset |

Tiêu chí FWHM_2 là 80–120 ns. SPIKE_L1L2_MAX và SPIKE_L5_MAX phải dưới 0.1 V, VMEM_L5 dưới 20 mV.

| Góc | FWHM_2 (ns) | PERIOD (µs) | SPIKE_L1L2_MAX | SPIKE_L5_MAX | VMEM_L5 (µV) | VOUT_HIGH (V) | Kết quả |
|---|---:|---:|---:|---:|---:|---:|---|
| TT | 92.12 | 1.364 | 5.059 nV | 5.044 nV | 175.1 | 1.808 | PASS |
| FF | 105.9 | 1.452 | 1.892 µV | 1.892 µV | 210.4 | 1.984 | PASS |
| SS | 88.11 | 1.296 | 3.090 nV | 2.895 nV | 144.2 | 1.631 | PASS |
| FS | 99.89 | 1.505 | 25.27 nV | 25.28 nV | 195.7 | 1.809 | PASS |
| SF | 84.66 | 1.237 | 3.035 nV | 3.136 nV | 156.9 | 1.808 | PASS |

**Quyết định** — Khóa Stage A sau khi đạt 5/5 góc trên Cadence Spectre. Chuyển sang dựng schematic Stage B Rev E cho `syn18_v02` và `stdp18_v02`.
