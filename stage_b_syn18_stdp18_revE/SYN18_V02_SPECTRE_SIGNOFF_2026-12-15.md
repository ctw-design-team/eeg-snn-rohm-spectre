# Stage B Rev E · Synapse và giới hạn dòng · 15/12/2026

**Cadence Spectre transient PASS 5/5 góc** theo kết quả lab ADE XL `Interactive.0`. Phạm vi gồm `syn18_v02` và `syn18_current_budget` ở mức schematic. STDP và tải 32 synapse ghép LIF vẫn đang mở.

## Thiết lập đo

- Library `tai_eeg_snn`, testbench `tb_syn18_v02`. Cadence Virtuoso / Spectre ADE XL, 0 lỗi, `bu40n1.mdl + bu40n1.skw` (chỉ ghi tên), `redefinedparams=warning`.
- `syn18_v02` gồm 28 MOS và một `mimcap` 16 fF (4 µm × 4 µm). Khối dùng chung `syn18_current_budget` dùng `MB_budget` (pmos18, W/L = 4/2 µm, m = 3).
- `bias18_v02` cấp PBIAS, VW_MIN và VW_MAX. Cặp MP_NB (4/2 µm) và MN_NB (2/1.2 µm) tạo NBIAS.
- Tran 50 µs, maxstep 1 ns. VDD_SRC tăng từ 0 V đến vdd trong 1 µs. READY = VDD. Kẹp VMEM ở 0 V để kiểm tra rò bất lợi nhất của PMOS MS_w.
- Đo rò lúc 44 µs khi PRE_SPIKE = 0. Xung PRE_SPIKE rộng 100 ns bắt đầu ở 45 µs. Lấy mẫu tại 45.05 µs với VW_MIN cho I_STRONG và VW_MAX cho I_WEAK.

## Kết quả Interactive.0

| Góc | VDD (V) | T (°C) | I_LEAK_1 (pA) | I_LEAK_32 (pA) | I_STRONG (nA) | I_WEAK (nA) | RATIO_SW | Kết quả |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| TT | 1.80 | 27 | 3.620 | 115.8 | 170.0 | 14.76 | 11.52× | PASS |
| FF | 1.98 | 125 | 28.64 | 916.4 | 165.5 | 14.47 | 11.44× | PASS |
| SS | 1.62 | −40 | 10.37 | 331.9 | 167.2 | 15.37 | 10.88× | PASS |
| FS | 1.80 | 27 | 3.955 | 126.6 | 180.4 | 16.13 | 11.19× | PASS |
| SF | 1.80 | 27 | 3.496 | 111.9 | 160.6 | 13.69 | 11.73× | PASS |

I_LEAK_32 lớn nhất ở FF 125 °C, đạt 916.4 pA (0.9164 nA), thấp hơn giới hạn 1 nA một khoảng 83.6 pA. Tỷ lệ mạnh/yếu từ 10.88× đến 11.73×.

## Đối chiếu I_STRONG với ngspice

So sánh theo cùng nhãn góc trong [báo cáo Rev E, mục 4](ROHM180_STAGE_B_PRE_DESIGN_REPORT_2026-12-14.md). Sai lệch tính bằng (Spectre / ngspice − 1) × 100% từ các giá trị hiển thị.

| Góc | Spectre (nA) | ngspice (nA) | Sai lệch |
|---|---:|---:|---:|
| TT | 170.0 | 170.64 | −0.38% |
| FF | 165.5 | 166.51 | −0.61% |
| SS | 167.2 | 168.16 | −0.57% |
| FS | 180.4 | 160.33 | +12.52% |
| SF | 160.6 | 181.31 | −11.42% |

**Chưa xác nhận sai lệch dưới 0.6% trên cả năm góc.** Giữ nguyên nhãn của lab. Cần đối chiếu section ADE XL với quy ước ngspice SF = NS/PF và FS = NF/PS, điều kiện phân cực và thời điểm lấy mẫu trước khi kết luận về tương quan giữa hai bộ mô phỏng.

## Việc tiếp theo

- Dựng schematic và xác minh `stdp18_v02` Rev E trên Spectre.
- Đo C_load của 32 synapse và undershoot VMEM khi ghép `lif18_v02` thực trên Spectre. Phép đo với VMEM kẹp 0 V chưa đánh giá được hai chỉ tiêu này.
