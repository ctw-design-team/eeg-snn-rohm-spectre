# CTW EEG/SNN — ROHM180 4-layer 2D patch classifier

**Cập nhật 15/12/2026 (VN).** Dự án chuyển từ EEG 1D sang benchmark nhận diện chữ số viết tay 2D 0–9. Công nghệ mục tiêu ROHM 180 nm, core 1.8 V, I/O 3.3 V. Stage A đã khóa sau kiểm chứng Spectre pre-layout ở 5 góc. Synapse Rev E đạt 5/5 góc transient trên Spectre. Bước tiếp theo là dựng và xác minh `stdp18_v02`.

## Kiến trúc đã chốt

Input 12 × 12 px = 144, 16 patch 3 × 3 không chồng lấp. 58 LIF cho ba tầng học; mục tiêu 960 crosspoint STDP 2.2 on-chip (chưa xác nhận ở PDK mới).

| Kết nối | Cấu trúc | Crosspoint | Fan-in | PRE fan-out | POST fan-out |
|---|---|---:|---:|---:|---:|
| 144 → 32 | 2 LIF/patch, STDP unsupervised + WTA | 288 | 9 | 2 | 9 |
| 32 → 16 | dense competitive STDP | 512 | 32 | 16 | 32 |
| 16 → 10 | dense teacher-supervised STDP | 160 | 16 | 10 | 16 |
| Tổng / max | 58 LIF | 960 | 32 | 16 | 32 |

L4 sử dụng đếm spike 8 bit bão hòa, argmax, VALID/TIE/OVERFLOW. SPI mode 0, CLK 50 MHz, dự kiến 28 pad (bao gồm IOVDD 3.3 V/IOVSS).

## Tiến độ (Stage A 15/12/2026, Stage C 16/12/2026, các dòng còn lại theo mốc 12/12/2026)

| Khối | Trạng thái | Bằng chứng / việc còn lại |
|---|---|---|
| Bước 0 MOS | ĐANG THỰC HIỆN | ID–VGS tại 3 corner đã có thật; chưa đủ dcOp/ID–VDS, AC MIM, DRC/LVS/PEX |
| Stage A · `bias18_v02` + `lif18_v02` | **LOCKED / SPECTRE PASS 5/5 CORNERS** | [Sign-off pre-layout 15/12/2026](stage_a_bias18_lif18/STAGE_A_SPECTRE_SIGNOFF_2026-12-15.md) · L1–L5, FWHM_2 84.66–105.9 ns |
| RTL V0.3 | ĐÓNG BĂNG logic | Icarus 6/6 PASS; Yosys generic check 0 lỗi, chưa mapped ROHM |
| Behavioral V0.3 | ỨNG VIÊN PRE-LAYOUT | 74.44% accuracy (268/360), TIE 8.61%, VALID 100%; accuracy chưa đạt ≥75% |
| Mini Spectre vectors | V0.2 chuẩn bị | Python CNT 5–0/0–8; chưa chạy Spectre hay revalidate V0.3 |
| Stage C mini 4-layer · `18 → 4 → 4 → 2` | **ngspice-42 PASS 5/5 PVT** (TT, SS, FF, SF, FS) | [Báo cáo 16/12/2026](reports/STAGE_C_MINI_4LAYER_NGSPICE_2026-12-16.md) · Trước sign-off Spectre, xác minh `vleak_unity_buf`, kiểm tra ngân sách CTM ≤ 10% và đánh giá dòng đỉnh FF ngoại suy 54.03 mA (5.8× LIF) |
| Physical design | CHƯA THỰC HIỆN | Chờ lab, Liberty, schematic, PVT/MC, layout |

Chi tiết: [PROGRESS.md](PROGRESS.md) · [CHANGELOG.md](CHANGELOG.md).

## Cập nhật lab 14/12/2026 — Stage A

- Schematic `bias18_v02` và `lif18_v02` đã dựng trong `tai_eeg_snn`; 5 lỗi audit đã sửa theo ghi nhận phiên lab.
- Kết quả DC ngày 14/12 đạt 9/9 tại TT/SS/FF. Xem cập nhật ngày 15/12 bên dưới về startup và nhãn dây.
- Chi tiết cấu hình, số liệu 5 corner, lưu ý layout và việc tiếp theo: [Stage A Progress Log — 14/12/2026](docs/stage_a_bias18_lif18_log_2026-12-14.md).
- Kiểm chứng ngspice 44.2 riêng (ứng viên `r5-C7` trên bộ dựng nội bộ): **10/10 Gate danh định (50/50)**, Gate 9 FF ripple VREF 13,760 mVpp tại maxstep 0,125 ns. Fan-out, dòng mạnh, tích lũy xung, góc chéo và offset đều đạt trong các ca đã đo; **stress HOLD** do TT ×R=0,85 có FWHM 78,700–78,937 ns, dưới 80 ns. Chưa phải kết quả Spectre LIF hoặc sign-off. [Bảng kết quả stress ngspice — 14/12/2026](docs/stage_a_ngspice_stress_2026-12-14.md).

## Cập nhật lab 15/12/2026 — Stage A

- [bias18_v02 — Cadence Spectre DC và startup 5 góc](stage_a_bias18_lif18/BIAS18_V02_SPECTRE_SIGNOFF_2026-12-15.md) · ADE XL `Interactive.4`, 0 lỗi mô phỏng. Đã sửa nhãn dây `VW_MIN` và `VW_MAX` trong `tb_bias18_v02`.
- **DC đạt 9/9** chỉ tiêu ±5% tại TT/SS/FF. SF và FS còn sai lệch DC khi chưa trim.
- **Startup đạt 5/5** với ramp 1 µs. VLEAK tại 40 µs khớp DC ở độ chính xác hiển thị.
- **L1–L5 đạt 5/5 góc** trên `tb_lif18_5func` (Interactive.7, 65 µs, 100 fF). Khóa Stage A và chuyển sang dựng schematic `syn18_v02` + `stdp18_v02` Rev E.

## Stage B Rev E — 15/12/2026

- [`syn18_v02` + `syn18_current_budget` · Spectre transient PASS 5/5](stage_b_syn18_stdp18_revE/SYN18_V02_SPECTRE_SIGNOFF_2026-12-15.md) · ADE XL Interactive.0, 0 lỗi. I_LEAK_32 lớn nhất 916.4 pA tại FF 125 °C, dưới 1 nA. RATIO_SW đạt 10.88×–11.73×.
- Cần đối chiếu ánh xạ SF/FS và điều kiện đo I_STRONG với ngspice. Chưa xác nhận sai số dưới 0.6% cho cả năm góc.
- Tiếp theo dựng và xác minh `stdp18_v02` Rev E. Còn đo C_load của 32 synapse và undershoot VMEM khi ghép `lif18_v02` trên Spectre.

### Mốc pre-design ngspice ngày 14/12/2026

**Đã hoàn tất pre-design Rev E trên ngspice 44.2. Các số liệu dưới đây thuộc mốc 14/12.**

- `syn18_v02` + `stdp18_v02`: thiết kế và re-size ROHM 180 nm, core 1,8 V; kết quả 5 PVT là pre-design, không phải sign-off.
- C_load 32 Synapse: 14.174 fF ≤ 16 fF (layout bắt buộc `shared-drain diffusion`); dòng rò FF 125 °C: 0.8826 nA ≤ 1 nA.
- STDP 2.2: cửa sổ 4.969–5.095 µs, 150/150 điểm đúng dấu LTP/LTD (3 tầng × 5 PVT), sai lệch kẹp ≤ 0.666 mV, retention FF 1 ms trôi ≤ 7.789 mV (MIM lý tưởng).
- CTM toàn chip: 617,482 / 6,350,400 µm² = 9.7235% ≤ 10% (dư 17,558 µm²; dự phòng hạ CW 448 fF → 400 fF nếu local density DRC căng; phương án dự phòng chưa được kiểm chứng, phải chạy lại STDP/retention trước khi đổi).

**Các phép kiểm tra còn mở**

- Undershoot VMEM = −80.2 mV tại FF (32 nhánh đồng thời): kiểm tra với `lif18_v02` thật và staggered firing trên Spectre. Không coi dòng dịch chuyển cạnh PRE là đã loại bỏ hoàn toàn.
- Chạy ghép trực tiếp 100% POST fan-out 32 ở SS/FF với `bias18_v02` thật trên Spectre (pre-design hiện tách trace tải và 32 writer).
- Kiểm tra DR71363 (VIA4 ≥ 1% CTM), local CTM density và Post-PEX sau layout.

Hồ sơ [Stage B Rev E](stage_b_syn18_stdp18_revE/) · [báo cáo](stage_b_syn18_stdp18_revE/ROHM180_STAGE_B_PRE_DESIGN_REPORT_2026-12-14.md) · [Excel](stage_b_syn18_stdp18_revE/ROHM180_StageB_PreDesign_Syn18_STDP18_2026-12-14.xlsx) · [ZIP thiết kế đầy đủ](stage_b_syn18_stdp18_revE/ROHM180_StageB_Syn18_STDP18_PRE_DESIGN_2026-12-14.zip) · [104 file đã giải nén, NDA-clean](stage_b_syn18_stdp18_revE/package/README.md).

Stage A7 Stress: [báo cáo](docs/stage_a_ngspice_stress_2026-12-14.md) · [workbook và ZIP 14/12/2026](artifacts/stage_a/2026-12-14/).

## Cấu trúc

- `lab/`: DC summary do dự án đo và checklist, không chứa PDK.
- `predesign/`: workbook LIF18 V0.2 đã lược bỏ ghi chú công nghệ chi tiết, các phép tính chưa xác nhận.
- `rtl/`: RTL Verilog-2001, testbench và log gốc V0.3.
- `behavioral/`: Python V0.3, warm-start V0.2, kết quả V0.1–V0.3 và vectors mini V0.2.

## Chạy lại

```bash
cd rtl
iverilog -g2001 -s tb_ctw_snn_ctrl_144 -o simv ctw_snn_ctrl_144.v tb_ctw_snn_ctrl_144.v
vvp simv
yosys -p 'read_verilog ctw_snn_ctrl_144.v; hierarchy -check -top ctw_snn_ctrl_144; synth -top ctw_snn_ctrl_144 -noabc; check -assert; stat'
```

```bash
cd behavioral
python -m pip install -r requirements.txt
python ctw_snn_behavior_144.py --out my_run
# Replay checkpoint (không huấn luyện lại):
python ctw_snn_behavior_144.py --load-weights results/v03/frozen_weights.npz --out my_replay
```

Hình kết quả Python V0.3:

![Confusion matrix and VW histogram](behavioral/results/v03/behavioral_results.png)

## NDA / phân loại bằng chứng

Không commit PDK gốc, model cards, skew files, thư viện, deck, netlist chứa include/model proprietary, ảnh/trích đoạn tài liệu công nghệ. Chỉ mã tự viết, số liệu tổng hợp do dự án tạo, dự toán và kết quả mô phỏng do dự án chạy. Các giá trị analog dự toán phải ghi **[Ước lượng khởi điểm — chờ xác nhận Spectre trên lab]**. Python và RTL không thay thế Spectre/DRC/LVS/PEX.
