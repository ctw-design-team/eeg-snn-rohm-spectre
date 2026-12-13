# Tiến độ 12/12/2026 — ROHM180 SNN

## 1. Bước 0 — kết quả DC thực chạy (Spectre)

Điều kiện cũ: W/L = 1/0.18 µm, |VDS| = 50 mV, |VGS| = 250 mV. Các dòng theo trị tuyệt đối. **Nguồn:** số liệu tổng hợp log và ViVA trong workbook V0.2; không đính kèm log PDK gốc.

| Corner | T | NMOS | PMOS |
|---|---:|---:|---:|
| SS | −40 °C | 4.551 pA | 1.2372 pA |
| TT | 27 °C | 1.515 nA | 657.86 pA |
| FF | 125 °C | 104.2 nA | 65.997 nA |

FF/SS: NMOS 22,896×, PMOS 53,344× (dấu phẩy là phân cách hàng nghìn, xấp xỉ). Đây là tỷ số ở điểm đo cũ, không phải hệ số dự báo Bước 1. Log NMOS cũ ghi rail 1.8 V cả ba nhiệt độ; chưa xác nhận ba rail riêng. Dòng pA gần mức iabstol 1 pA nên cần kiểm độ nhạy. CSV: [mos summary](lab/mos_dc_summary_2026-12-12.csv).

### Lab tiếp theo (chưa chạy)

- PVT kế hoạch: TT 1.80 V/27 °C, SS 1.62 V/−40 °C, FF 1.98 V/125 °C; kiểm rail và corner thực trong log.
- MOS: conservative; 6 sweep ID–VGS/OP ở |VDS|=0.9 V, 3 corner × L=0.18/1.0 µm; kiểm region, gm/ID, vth, ro, vdsat trong dải 5–550 nA.
- ID–VDS: ưu tiên L=1 µm, hai mức 10 và 200 nA (N/P cùng test); L=0.18 µm bổ sung đối chiếu nếu cần đủ hai L. Trích Vcomp tại sai số dòng ≤5%.
- MIM: AC tách capacitance mutual và bottom-plate parasitic, schematic/PEX. Không có kết quả thực chạy.
- Smoke 1 MOS + 1 MIM: DRC/LVS/PEX; xác nhận yêu cầu CTM tại lab, không sao chép nội dung rule.
- 15 phút là mục tiêu riêng cho sweep MOS khi setup sẵn; AC MIM và smoke layout làm cùng buổi, thời gian chưa xác nhận.

## 2. Bước 1 — LIF18 V0.2

**[Ước lượng khởi điểm — chờ xác nhận Spectre trên lab]**

| Hạng mục | Giá trị khởi điểm |
|---|---|
| Bias step-down | IREF=550 nA; XTAIL/XIT m=2 thay m=55 |
| Số unit riêng XTAIL/XIT | 58×2×55=6,380 → 58×2×2=232, giảm 96.36%; không phải tỷ lệ giảm diện tích chip |
| VREF danh định LIF18 | 0.65 V |
| ICMR tại SS giả định | 0.20–0.87 V; biên trên 0.22 V thay 0.07 V, chưa đo |
| CMEM / CTIMER | 100 / 65 fF |
| IINJ / ILEAK / ITIMER | 20 / 5 / 550 nA |
| Integrate | 3.67 µs từ 0.10 V → 0.65 V, bỏ trễ comparator |
| Leak | 10 µs từ 0.65 V → 0.15 V |
| Timer | 94.55 ns (ΔVtimer 0.8 V) |
| CW | 100 / 150 / 300 fF |

CTM budget (nominal 1 fF/µm², chỉ 58 CMEM + 58 CTIMER + 960 CW; chưa gồm trace/dummy):

| CW fF | Area µm² | Die tối thiểu mm² với 15% | 1×1 mm | 1.5×1.5 mm | 2×2 mm |
|---:|---:|---:|---:|---:|---:|
| 100 | 105570 | 0.7038 | 10.557% | 4.692% | 2.639% |
| 150 | 153570 | 1.0238 | 15.357% | 6.825% | 3.839% |
| 300 | 297570 | 1.9838 | 29.757% | 13.225% | 7.439% |

Giới hạn dự toán CTM ≤15% (tham chiếu Rule 13, chỉ số tổng hợp người dùng cho phép). Chưa có die thực, DRC hay PEX. Workbook: [ROHM180_LIF18_Lab.xlsx](predesign/ROHM180_LIF18_Lab.xlsx) — bản xuất NDA-safe, không sửa file lab gốc. Lưu ý fit AC MIM trong workbook gốc không đồng nhất hình học mẫu thứ ba (15×15 trong bảng vs. 15×20 trong công thức); cần đồng nhất trước khi đo/fit.

## 3. RTL V0.3 — kết quả thực chạy, đóng băng logic

Icarus regression 6/6 PASS, 0 error. Phiên bản 12.0 theo ghi nhận phiên chạy; log regression đính kèm không in banner phiên bản. Yosys 0.23: 665 FF, 3,443 combinational primitives, tổng 4,108 generic primitives, check 0 problems; một warning hạ memory thành registers. Chưa ánh xạ stdcell ROHM, chưa STA/Genus/Innovus.

- N_BURSTS 5-bit (1–31, default 16), SPI `0x05` + 1 byte; giữ bốn opcode cũ.
- 16×16=256 slot, PRE peak 9/144; bộ đếm tích lũy xuyên 16 burst (CNT5=16).
- Preset W_RST/W_INIT 64 CLK=1.28 µs tại 50 MHz, BUSY interlock.
- 28 pad dự kiến, bao gồm IOVDD/IOVSS; chưa chốt pad ring, pinout vật lý và level shifter.
- Log gốc [regression](rtl/results/regression.log), [synthesis](rtl/results/synthesis.log).

## 4. Behavioral SNN V0.3 — thực chạy Python, chưa là Spectre

Load_digits 8×8 → 12×12, không backprop. V0.2/V0.3 dùng đúng split Train 1257 / Val 180 / Test 360; V0.3 không dùng Test để tune, nhưng Test đã được xem ở V0.2. V0.1 dùng tập split trước đó nên chỉ so mốc lịch sử, không kết luận đối chứng cùng split.

| Phiên bản | Test accuracy | TIE | VALID |
|---|---:|---:|---:|
| V0.1 | 20.56% | 63.61% | 100% |
| V0.2 | 68.61% | 29.72% | 100% |
| V0.3 | 74.44% (268/360) | 8.61% (31/360) | 100% |

Validation V0.3: accuracy 67.22%, TIE 7.78%, VALID 100%. Accuracy target ≥75% chưa đạt (thiếu 2 ảnh); TIE <10% PASS. Đúng không hòa 254/360; true margin ≥2: 215/360; true 5–15, strongest wrong ≤3: 72/360. Mean đúng/sai mạnh nhất: V0.2 15.96/15.16 → V0.3 3.05/1.33. 93/160 L4 weights sát biên 1%; không có weight ra ngoài [0.25,1.35] V.

**[Ước lượng khởi điểm — chờ xác nhận Spectre trên lab]**: POST cả 58 LIF 100 ns; I_syn_max 250/150/120 nA; L4 VREF 0.70 V (L2/L3 0.65 V); 1-bus inhibition delay 20 ns, nominal drop 0.60 V/100 ns (~600 nA equivalent), cần trim và self-exclusion. 16 burst, slot 60 ns, scan 15.36 µs, RTL count window 20.48 µs. LIF18 core common design; L4 dùng bias riêng. Đây là proxy hành vi, không phải số đo analog. Warm-start V0.2, L1 frozen, train-only L3 homeostasis 4 lượt, L4 selective teacher replay STDP 30 epoch; offline programming/replay được giả định, chưa chứng minh on-chip autonomous learning. Cấu hình huấn luyện và inference khác nhau, xem metrics.

Artifacts: [metrics](behavioral/results/v03/metrics.json), [confusion CSV](behavioral/results/v03/confusion_matrix.csv), [histogram](behavioral/results/v03/behavioral_results.png), VW CSVs, predictions, split và checkpoint.

### Mini 18 → 4 → 4 → 2 (V0.2)

Hai vector chữ số 0/1: Python CNT [5,0] và [0,8], TIE=0. Diagnostic hand preset (không phải mini-classifier STDP đã học), L3 POST 200 ns theo V0.2. Chưa chạy Spectre, chưa tái xác nhận với V0.3 POST 100 ns/INH. File cases/PWL/weights tại [mini V0.2](behavioral/spectre_18_4_4_2/v02/).

## 5. Quyết định cuối ngày

RTL V0.3 đóng băng ở mức logic; Behavioral V0.3 ứng viên pre-layout (accuracy Gate chưa đạt). Bước 0/1 chưa đóng; chưa có bằng chứng DRC/LVS/PEX, cell LIF18 hay STDP chạy trên ROHM. Ưu tiên buổi lab: MOS dcOp/compliance → MIM AC → smoke DRC/LVS/PEX → 5 test LIF18 → xác nhận POST 100 ns và shunt L4.
