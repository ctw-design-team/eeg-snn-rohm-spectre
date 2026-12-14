# ROHM 180 nm — Báo cáo kỹ thuật Synapse 2.2 và STDP 2.2

**PRE-DESIGN (chờ sign-off Cadence Spectre)**

Phiên thiết kế từ ngày 14/12/2026 (GMT+7). Ứng viên cuối E. Library tai_eeg_snn. Công nghệ core 1,8 V; pin nguồn/đất VDD/GND.

## 1. Kết luận kỹ thuật

**Đủ cơ sở dựng schematic pre-design của hai khối, chưa freeze layout hay ký sign-off.** Không thay đổi bias18_v02 / lif18_v02 r5-C7 đã kiểm Chặng A.

- Model gốc đúng hash; chỉ nmos18 và pmos18. 165 dòng sizing MOS theo leaf cell, bao gồm m và D/G/S/B, kiểm W/L/bin tự động. Không phải tổng MOS chip.
- Fan-in 32 thật: C32 tối đa **14.174 fF**, FF OFF **0.882639 nA**, trong miền VMEM đo đến 1,15 V. Điều kiện bắt buộc: drain đôi chung diffusion.
- STDP có 225 điểm transient bộ ghi có CW và guard, nhận mẫu trace thực đã mô phỏng tải; 150/150 điểm trong cửa sổ kiểm |Δt|=0,2–4,5 µs đúng dấu. Fan-out và trace-driver được đánh giá riêng, nêu phương pháp tại mục 5.
- CTM **617,482 µm²**, 9.7235% die, dư 17,558 µm².
- Xóa đường xả dẫn điện DC qua XPD từ VMEM về GND. Tuy nhiên vẫn có dòng dịch chuyển âm ở cạnh PRE và undershoot VMEM tối đa -80.2 mV trong stress 32 nhánh. **HOLD nếu đặc tả được hiểu là không có dòng âm tức thời hoặc VMEM không bao giờ âm.** Không đồng nhất dòng dịch chuyển với lỗi xả ngược DC; cần Spectre/PEX xác định biên an toàn.

### Revision và quyết định thiết kế

GF180 Stage 2.1 kéo VSRC xuống GND bằng XPD; Stage 2.2 có READY và hai NMOS nối tầng dưới XPD. Không port nguyên W/L vì headroom và leakage khác. Phương án PMOS nối tầng phía nguồn ban đầu còn đuôi bơm do nút nổi. Follower VW bật/tắt theo PRE gây trôi dư tới 5,01 mV sau 12 PRE. Chuyển sang follower luôn hoạt động, mux gate phía sau follower giảm xuống 0,160 mV/12 PRE ở test đọc riêng.

32 nhánh mạnh nguồn trực tiếp VDD đẩy VMEM tới gần rail, FF khoảng 1,885 V và 9 spike/8 PRE ở stress cũ. Giữ nguyên LIF và thêm PMOS current budget chia sẻ một neuron. Vì vậy tổng dòng bị giới hạn khi đồng thời nhiều nhánh; **không còn phép cộng dòng tuyến tính tuyệt đối ở vùng quá tải**. Đây là thay đổi kiến trúc có chủ ý.

Writer ban đầu có LTD sai dấu vì nút ghi nổi. Thêm precharge DSTEP/USTEP, preset WORK và CW. Driver VG0/PTR rev C được tăng độ cứng cho nhóm bốn trace. Guard rev D với comparator 5T N không đủ swing common-mode cao FF; rev E thêm stage đổi mức, khắc phục lỗi chặn ghi sát biên.

## 2. Nguồn và PVT

- Nguồn cục bộ được cấp: rohm018_cadence.zip (bu40n1.mdl, bu40n1.skw), vdecRO180PDK.zip, Rule.pdf, ROHM180_Audit_6_Sources_Stage3_4_2026-12-13.md (mục 2.3, 2.4, 3.2, 4, 6). Đọc file gốc trong vùng riêng, không xuất nội dung PDK/card.
- [GF180 Stage 2.1 netlist](https://github.com/rakuichijo2001-sketch/eeg-snn-gf180mcu/blob/main/stage2_snn/01_synapse/netlist/ctw_synapse.spice), blob 170e4e9750e64725c4d68ddab3531dead4b3f846; [Stage 2.2 netlist](https://github.com/rakuichijo2001-sketch/eeg-snn-gf180mcu/blob/main/stage2_snn/02_stdp/netlist/ctw_stdp.spice), blob 8cecc235a5d2e728fa6ac201dc05d0e95d0f15d0; [kiến trúc Stage 2.2](https://github.com/rakuichijo2001-sketch/eeg-snn-gf180mcu/blob/main/docs/stage2/02_stdp/DESIGN.md). Main tree 0e761dbc1e6cd0d19779c24b84f3d4adbe4689df. Repo GF truy cập được ở chủ sở hữu gốc, không phải bản chuyển org.
- [Log Spectre Stage A ngày 14/12](https://github.com/ctw-design-team/eeg-snn-rohm-spectre/blob/main/docs/stage_a_bias18_lif18_log_2026-12-14.md), blob e09677b2361180dc2f9fda65d55366a093358fad; [stress Stage A r5-C7](https://github.com/ctw-design-team/eeg-snn-rohm-spectre/blob/main/docs/stage_a_ngspice_stress_2026-12-14.md), blob 875e597c383959cb8ca714861f6f56034d20db2d. Main tree 5a842c5ef2d7f0ec07178876c43e37e517c3e915.
- ZIP Stage A7 kiểm SHA-256 b31a0bd4675afb91a1ea6391eb32451caafe0d0f16671065e34e2939579b5c07; circuit-only LIF reconstruction kiểm SHA-256 aa6426b6e8924be6ddca6d3d43c47f9de603657d3721bd2bcd5b5a7e49c4b7f1.

**Model SHA-256:**

- bu40n1.mdl: ea93afcb735078214cf76301f00477f82431a8d81a11f1b127f1336b21d122e9
- bu40n1.skw: 4bc9fa4c006d7f6287cde2f4329f500c467b8bf31f6af46c4e11900f01db0b7a

Mô phỏng thực chạy ngspice-44.2 shared library. Đọc 22 core model N/P; chuyển cú pháp HSPICE LEVEL 53 sang BSIM3 LEVEL 49 và biểu thức trong bộ nhớ, chọn N/P section skew riêng. Không sửa hệ số điện, không dùng _hung hay HN/HP. Không xuất card chuyển đổi. Ca AC tái sử dụng trạng thái alter ở FF có bất nhất, đã loại và đo bằng deck/model khởi tạo mới; không dùng số liệu thử thất bại làm PASS.

| Góc | Section N/P | VDD (V) | T (°C) | PBIAS (V) | VLEAK (mV) | VREF (mV) | VW_MIN (V) | VW_MAX (V) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | NT/PT | 1.80 | 27 | 1.338 | 316.5 | 664.3 | 1.1640 | 1.354 |
| SS | NS/PS | 1.62 | -40 | 1.037 | 448.3 | 647.3 | 0.8852 | 1.063 |
| FF | NF/PF | 1.98 | 125 | 1.665 | 160.9 | 659.0 | 1.4600 | 1.664 |
| SF | NS/PF | 1.80 | 27 | 1.403 | 371.1 | 712.5 | 1.2360 | 1.420 |
| FS | NF/PS | 1.80 | 27 | 1.274 | 262.0 | 618.1 | 1.0920 | 1.288 |


SS dùng chính xác VW_MIN=0,8852 V từ log (yêu cầu làm tròn 0,885). SF/FS lấy log ADE 1,8 V/27 °C. Log Spectre xác nhận nhãn VW_MIN/MAX từng nối đảo, ở đây luôn theo thứ tự điện áp tăng. Cũng cần phân biệt 9/9 chỉ tiêu I550/I5/VREF TT/SS/FF đã đạt; SF/FS có chỉ tiêu bias vượt ±5%, vẫn lấy **giá trị thực**. Không tự coi toàn bộ dung sai bias ở hai góc chéo đã PASS. Bias-pin fixture dùng các mức DC bên trên. LIF dùng reconstruction Stage A C7, không giả là netlist Cadence nguyên bản. Stage A còn HOLD stress lpph −15% đối với FWHM; không thay đổi trạng thái ấy.

## 3. Sizing và pin

### 3.1 Synapse

SYN18_V02 pin PRE_SPIKE VW VMEM READY NBIAS VSRC VDD GND. VSRC là rail nội bộ, không phải nguồn/pad bổ sung.

- MP_W (MS_w) 0,44/5 µm, m=1, P.6, D=VMEM, G=WG, S=VSRC, B=VDD. L dài giảm OFF FF, W hẹp giảm tải. Follower N-input luôn bias, cách ly CW; C_WB=16 fF (4×4). PRE∧READY qua logic non-overlap; OFF clamp WG lên VDD. Không có XPD kéo xuống đất.
- SYN18_CURRENT_BUDGET pin PBIAS VSRC VDD GND, PMOS 4/2 µm m=3, một cell/neuron nhận xung (58 cell). Đo dòng plateau chứ không gọi giới hạn tức thời cho dòng dịch chuyển cạnh. NBIAS từ PBIAS trong bank 32 crosspoint, C_NBIAS512 fF.
- Pair diffusion layout output: W=0,44, khoảng chung giữa gate 0,56 µm, AD chia mỗi device 0,1232 µm², PD=1,00 µm. Một tiếp điểm chung trong diffusion; 16 cặp ở fan-in32. Source contacted; MOS W<0,44 cần dogbone/contact audit. Nếu fan-in lẻ có một drain riêng, không được tự coi mọi Wmin có contact hợp lệ. Kiểm DRC/LVS/PEX.
- VDD phải có điện khi VMEM hoạt động, READY giữ 0 trước preset. Không có bảo vệ cấp sai rail khi VDD tắt.

### 3.2 STDP

- STDP18_V02 (tên netlist stdp18_v02) có CW=448 fF (7×8×8), hai nhánh PMOS ghi về VWRITE_LO/HI, trace giảm dẫn khi tuổi tăng, precharge nút step, preset WORK+CW, iso inference. Δt=tPOST−tPRE: LTP làm VW giảm, LTD làm VW tăng. Hai xung overlap được logic chặn.
- STDP18_CLIP_GUARD bắt buộc theo từng crosspoint: comparator VW>VWRITE_LO cho phép PRE_OK vào nhánh LTP, comparator VW<VWRITE_HI cho phép POST_OK vào nhánh LTD; Rev E dùng N diff pair 5T rồi PMOS common-source/NMOS sink và inverter. Không có clamp xả trực tiếp CW về đất.
- STDP18_REF_BANK gồm follower NMOS hai tầng cho VW_MIN/MAX và VINIT, ladder lpph 6k–24k–24k–6k. Rail ghi nằm trong khoảng khoảng 10% và 90% span, guard dừng theo rail nội bộ, không ép đạt đúng điện áp biên raw; **đọc** đủ VW_MIN→VW_MAX, **học** dùng guard bên trong.
- STDP18_TRACE: TR reset về VG0 replica, nạp theo dòng nA từ VLEAK→PTR. TR=256 fF (4×64), timer TV=36 fF (6×6), comparator so TV với VREF cho VALID. PRE replica NMOS m=12, POST m=10, PMOS theo W/L writer 0,44/2. Driver VG0 và PTR chia group tối đa 4 trace đồng thời, PTR mirror N/P m4 cùng tỷ số, C_PTR128 fF.
- STDP18_CTRL: LEARN=LEARN_EN∧READY∧!W_RST; preset W_RST được phép khi READY=0. Đề xuất giữ W_RST ≥5 µs sau khi bias settle, xác minh VW, nhả W_RST rồi READY và reset LIF; chỉ bật learn khi học. Bench ramp/preset đồng thời 32 CW trên Spectre là việc còn phải kiểm.
- Mạng: 288 (PRE 2 / POST 9), 512 (16/32), 160 (10/16), tổng 960 CW + 192 PRE trace + 58 POST trace =250. 30 ref bank 32 crosspoint/bank; nhóm 4 PRE 48/POST 15; 58 LIF/budget. Chưa mô phỏng huấn luyện chữ số toàn mạng.

File circuit-only ROHM180_syn18_stdp18_v02.spice gồm 9 leaf cell, crosspoint18_v02 và pair18_v02. MOS_sizing.csv ghi từng D/G/S/B, W/L/m, bin, AD/AS/PD/PS; MIM_sizing.csv ghi unit W/L/C/m; LPPH_sizing.csv ghi W=3 µm, L/Rinput/R hiệu dụng. Đặt từng unit vật lý khi multiplier >1. Auto-bin N/P trong CDF, kiểm Spectre chọn bin. Netlist xuất đã chạy DC preset wrapper, pulse syn/budget và xung LTP của guarded writer (xem results/export_smoke.txt). Không tuyên bố là file OA/Spectre gốc.

## 4. Synapse — 5 PVT

| Góc | C32 max (fF) | I32 OFF max (nA) | I_syn mạnh → yếu (nA) | Q_syn mạnh → yếu (fC) | Q âm nhỏ nhất (fC) |
| --- | --- | --- | --- | --- | --- |
| TT | 12.894 | 0.002146 | 170.64 → 19.43 | 16.515 → 1.941 | -1.410 |
| SS | 14.174 | 0.000052 | 168.16 → 19.54 | 16.160 → 1.914 | -1.085 |
| FF | 12.663 | 0.882639 | 166.51 → 18.55 | 16.095 → 1.901 | -1.593 |
| SF | 13.230 | 0.015246 | 181.31 → 20.90 | 17.558 → 2.098 | -1.558 |
| FS | 12.590 | 0.000356 | 160.33 → 18.09 | 15.533 → 1.785 | -1.313 |


DC 11 VW qua 0→VDD cho PRE on/OFF/READY thấp; thêm VW=0 trước preset, 7,175 mẫu DC. Dòng âm DC nhỏ nhất -2.804e-12 nA (dư số học), không phát hiện đường hút DC đáng kể. I_plateau là trung bình 20–80 ns của PRE 100 ns tại VMEM≈VREF/2 qua 1 kΩ, 21 VW/pulse × 5 góc, dùng pulse thứ hai. Q tích phân baseline-corrected từ trước cạnh 30 ns đến 250 ns sau cạnh xuống. Q giảm đơn điệu ở cả 5 góc, tỷ số mạnh/yếu khoảng 8,37–8,70; Qtail 40–250 ns sau OFF ≤7.214e-07 fC. Q âm cạnh không bằng zero.

32 synapse thật, NBIAS và budget chung; AC 10 kHz–100 MHz, các trạng thái 0/1/5/32 on ở biên miền kiểm, VW min/mid/max; VMEM 0,01, VREF, VREF+0,15, 1,15 V. 800 mẫu AC. Cách tính C=|Im(Y)/(2πf)|, SS max 14.174 fF, margin 1.826 fF còn phải dành cho routing/PEX. FF OFF 0.882639 nA. Drain riêng lẻ vượt 16 fF ở control AC. Không tính 32×một MOS lý tưởng để đánh PASS.

![I/Q](figures/Synapse_I_Q_PVT.png)

![Fanin](figures/Fan_in_32_C_Leak.png)

### LIF nhận dòng, 32 nhánh đồng thời

| Góc | Plateau budget (nA) | Spike/6 PRE | FWHM (ns) | VMEM max (V) | VMEM min (mV) | Spike quiet |
| --- | --- | --- | --- | --- | --- | --- |
| TT | 823.4–823.8 | 2/6 | 92.24–93.65 | 0.926 | -60.51 | 0 |
| SS | 786.1–786.3 | 3/6 | 89.72–91.00 | 0.713 | -45.27 | 0 |
| FF | 813.7–813.9 | 2/6 | 107.52–107.54 | 0.912 | -80.23 | 0 |
| SF | 868.7–869.1 | 2/6 | 101.06–102.51 | 1.124 | -61.75 | 0 |
| FS | 766.2–766.5 | 2/6 | 86.13–86.79 | 0.884 | -58.69 | 0 |


6 PRE mạnh, 100 ns, period 1 µs, 32 synapse thật, netlist reconstruction Stage A exact hash và cấp PBIAS/VLEAK/VREF DC đúng log qua fixture. Không spike trước release/quiet sau 0,4 µs kể từ PRE cuối; FWHM tại 50% VDD. 2–3 spike/6 PRE là tích lũy/reset hợp lý, không đòi mỗi PRE một spike. Dòng plateau median ở 25–75 ns; đỉnh dòng dịch chuyển không bị giới hạn ở giá trị plateau. VMEM cực đại <1,15 V, phù hợp miền AC đã quét. Undershoot âm trong bảng cần kiểm PEX/Spectre, không phải PASS về xung âm tuyệt đối.

![LIF](figures/LIF_fanin32_current_limited.png)

## 5. STDP — đường học, fan-out, guard và retention

### 5.1 Đường học, 3 tầng × 5 PVT

Định nghĩa ΔVW=VW_after−VW_before: LTP giảm VW. Để tách nhạy tải trace khỏi writer, dùng **hai pass thật ngspice**. Pass trace chạy transistor-level với tải gate MOS đo AC (analog khoảng 6,27–8,19 fF/gate, logic 2,64–2,70 fF/gate); fixture rail từ OP bank cuối C và bias DC ADE. Pass writer lấy mẫu TR/VALID của trace tại đúng tuổi Δt trong suốt 100 ns write (11 điểm), chạy **writer/CW/guard thật** từ IC VINIT chuẩn để so ΔVW. Tách back-action và rail load để tránh nhầm curve với mô phỏng tích hợp 960 crosspoint; kiểm fan-out toàn writer riêng. Đọc dấu trên 15 điểm Δt/corner/tầng, không nội suy hàm học giả.

| Góc/tầng | ΔVW+0,5µs (mV) | ΔVW−0,5µs (mV) | Tỷ lệ LTD/LTP | Đúng dấu | Timeout PRE/POST (µs) |
| --- | --- | --- | --- | --- | --- |
| FF/L1_2 | -7.682 | +6.098 | 0.794 | 10/10 | 5.025 / 5.004 |
| FF/L2_3 | -7.890 | +6.418 | 0.813 | 10/10 | 4.988 / 4.969 |
| FF/L3_4 | -7.818 | +6.230 | 0.797 | 10/10 | 4.999 / 4.988 |
| FS/L1_2 | -6.060 | +5.964 | 0.984 | 10/10 | 5.095 / 5.051 |
| FS/L2_3 | -6.146 | +6.114 | 0.995 | 10/10 | 5.029 / 5.019 |
| FS/L3_4 | -6.119 | +6.025 | 0.985 | 10/10 | 5.046 / 5.029 |
| SF/L1_2 | -7.043 | +6.151 | 0.873 | 10/10 | 5.059 / 5.022 |
| SF/L2_3 | -7.281 | +6.523 | 0.896 | 10/10 | 5.010 / 4.993 |
| SF/L3_4 | -7.202 | +6.306 | 0.875 | 10/10 | 5.020 / 5.010 |
| SS/L1_2 | -5.218 | +5.872 | 1.125 | 10/10 | 5.034 / 5.033 |
| SS/L2_3 | -5.316 | +6.044 | 1.137 | 10/10 | 5.013 / 5.002 |
| SS/L3_4 | -5.282 | +5.938 | 1.124 | 10/10 | 5.021 / 5.013 |
| TT/L1_2 | -6.743 | +5.888 | 0.873 | 10/10 | 5.043 / 5.025 |
| TT/L2_3 | -6.892 | +6.127 | 0.889 | 10/10 | 5.006 / 4.995 |
| TT/L3_4 | -6.844 | +5.985 | 0.874 | 10/10 | 5.019 / 5.006 |


Tổng 150/150 đúng dấu trong 0,2–4,5 µs. Tỷ lệ |LTD/LTP| tại ±0,5 µs: 0.794–1.137; dư ở ±5,5 µs ≤0.0138 mV, Δt=0 ≤0.0138 mV trong pass writer theo mẫu trace. Cặp xung chồng nhỏ hơn 100 ns và điểm chính xác ±5 µs cần Spectre đánh giá (partial write khi VALID chuyển); không công bố cutoff digital tuyệt đối mọi PVT.

![STDP](figures/STDP_curves_all_layers_PVT.png)

### 5.2 Fan-out, buffer nhóm

30 tổ hợp trace: timeout 4.969–5.095 µs. Driver C reset đồng thời bốn trace có tải 16 PRE/32 POST, sai số TR cuối reset lớn nhất 12.131 mV; timeout 4.923–4.994 µs. Dung sai đề xuất pre-design ±0,15 µs quanh 5 và reset error ≤20 mV (không phải spec foundry). Bank rail DC với tải đối chiều ±1,6 µA được lưu riêng Ref_bank_DC.csv.

| Góc | Fan-out | Δt (µs) | ΔVW mọi writer min…max (mV) | Phép kiểm |
| --- | --- | --- | --- | --- |
| FF | 16 | +0.5 | -7.2690 … -7.2689 | Trace thật + toàn bộ writer |
| FF | 32 | -0.5 | +5.8664 … +5.8664 | Mẫu trace tải + toàn bộ writer |
| FS | 16 | +0.5 | -5.4821 … -5.4821 | Trace thật + toàn bộ writer |
| FS | 32 | -0.5 | +6.5326 … +6.5327 | Trace thật + toàn bộ writer |
| SF | 16 | +0.5 | -6.6334 … -6.6334 | Trace thật + toàn bộ writer |
| SF | 32 | -0.5 | +7.2453 … +7.2454 | Trace thật + toàn bộ writer |
| SS | 16 | +0.5 | -4.6476 … -4.6475 | Trace thật + toàn bộ writer |
| SS | 32 | -0.5 | +6.0329 … +6.0329 | Mẫu trace tải + toàn bộ writer |
| TT | 16 | +0.5 | -5.9879 … -5.9879 | Trace thật + toàn bộ writer |
| TT | 32 | -0.5 | +6.8159 … +6.8159 | Trace thật + toàn bộ writer |


16/32 writer và CW thật; SS/FF POST32 là ca tải trace đã đo + 32 writer chạy transient nhận mẫu trace, không gọi là nối đầy đủ 32 writer thật vào trace thật cùng một transient. Các hàng còn lại nối trace và các writer thật. Rail bias giữ bằng fixture DC trong phép fan-out; driver group thật kiểm riêng. Kết quả đúng dấu và VW trong hard window; cần Spectre kiểm full array back-action/ripple.

![Group4](figures/Trace_group4_reset.png)

### 5.3 Clamp hard window và cân bằng ghi

| Góc | VWRITE_LO/VHI (V) | Ngưỡng dưới/trên (V) | Dư địa thấp (mV) | Dư địa cao (mV) | ALT32 (% span) |
| --- | --- | --- | --- | --- | --- |
| FF | 1.47943 / 1.64153 | 1.47887 / 1.64207 | 14.142 | 29.857 | 8.55 |
| FS | 1.11061 / 1.26630 | 1.11013 / 1.26693 | 16.289 | 24.400 | 3.78 |
| SF | 1.25328 / 1.39950 | 1.25302 / 1.39930 | 13.036 | 23.707 | 7.65 |
| SS | 0.90185 / 1.04306 | 0.90165 / 1.04300 | 15.480 | 20.167 | 1.64 |
| TT | 1.18194 / 1.33291 | 1.18158 / 1.33357 | 15.157 | 23.512 | 4.98 |


Guard DC sai số ngưỡng lớn nhất 0.666 mV. Stress 32 lần ghi mạnh (IC preset 15%/85%, TR=VG0 replica), và 32 xen kẽ từ giữa (16+16), cùng writer áp dụng 3 tầng. Biên thấp/cao tối thiểu 13.036/20.167 mV; bước cuối near-bound ≤0.0260 mV. ALT32 trôi tối đa 8.551% span, nhỏ hơn guardrail đề xuất 10%; không chạm hard bounds. Không coi đây là accuracy training MNIST.

### 5.4 Retention FF 125 °C

| Mode | gmin (S) | Preset (% span) | Hold (ms) | Drift (mV) | Max abs (mV) |
| --- | --- | --- | --- | --- | --- |
| 12PRE | 1e-15 | 10 | 0.012 | +0.0936 | 0.3893 |
| 12PRE | 1e-15 | 50 | 0.012 | +0.0935 | 0.4035 |
| 12PRE | 1e-15 | 90 | 0.012 | +0.0777 | 0.4119 |
| quiet | 1e-13 | 10 | 1.000 | +7.7892 | 7.7864 |
| quiet | 1e-13 | 50 | 1.000 | +7.7860 | 7.7832 |
| quiet | 1e-13 | 90 | 1.000 | +6.8430 | 6.8403 |
| quiet | 1e-15 | 10 | 1.000 | +7.7892 | 7.7864 |
| quiet | 1e-15 | 50 | 1.000 | +7.7860 | 7.7832 |
| quiet | 1e-15 | 90 | 1.000 | +6.8430 | 6.8403 |
| quiet | 1e-16 | 10 | 1.000 | +7.7892 | 7.7864 |
| quiet | 1e-16 | 50 | 1.000 | +7.7860 | 7.7832 |
| quiet | 1e-16 | 90 | 1.000 | +6.8430 | 6.8403 |


Quiet 1 ms worst 7.7892 mV, 3.82% span FF (204 mV), chưa chạm mức 10%. Gmin 10^-16/10^-15/10^-13 cho kết quả tương đương. LEARN=0, guard E + synapse, 12 PRE dư ≤0.0936 mV, dao động tức thời ≤0.4119 mV. Tụ MIM CDF là lý tưởng, không có leakage MIM/PEX/mismatch model đã xác nhận; không suy ra retention silicon thực.

![Retention](figures/Retention_FF_1ms.png)

## 6. CTM và VIA4

| Nhóm | CTM (µm²) |
| --- | --- |
| L1_2 | 185,024 |
| L2_3 | 251,584 |
| L3_4 | 81,832 |
| LIF18 r5-C7 | 8,700 |
| POST trace refs | 5,760 |
| PRE trace refs | 18,432 |
| Shared ref banks | 57,600 |
| bias18_v02 | 8,550 |
| Tổng | 617,482 |
| Giới hạn | 635,040 |
| Dư địa | 17,558 |


Die 2.520×2.520 µm = 6.350.400 µm². Csq=1,000 fF/µm² (dấu phẩy thập phân: 1 fF/µm²). 960×CW 430.080; C_WB 15.360; 250 trace TR/TV 73.000; 58 LIF C_MEM100f và C_TIMER50f 8.700; bias C_COMP150f, C_VREF_RAW1p, C_VREF_BUF7p, C_VLEAK200f, C_PBIAS200f 8.550; ref banks 57.600; 63 trace refs 24.192. Không cộng tụ load fixture. CTM top plate, không phải footprint CBM/đường dây.

| Unit MIM (µm) | C (fF) | VIA4 tối thiểu | VIA4 kế hoạch | Diện tích VIA4/CTM |
| --- | --- | --- | --- | --- |
| 4×4 | 16 | 2 | 4 | 3.2400% |
| 5×5 | 25 | 2 | 4 | 2.0736% |
| 6×6 | 36 | 3 | 6 | 2.1600% |
| 8×8 | 64 | 5 | 8 | 1.6200% |
| 10×10 | 100 | 8 | 8 | 1.0368% |


Tất cả unit 4–10 µm, trên grid 0,04 µm, đúng giới hạn. VIA4 cut 0,36×0,36, pitch 2,36 µm; hai hàng, enclosure CTM 0,24 µm. Min = ceil(0,01×W×L/0,1296). Plan = 2×floor((W−0,48+2)/2,36). Unit 8×8 chọn tâm x=0,42/2,78/5,14/7,50, y=0,42/7,58 µm. 10×10 có 8 cut =1,0368%, sát biên; phải kiểm PCell ROD sinh đủ, count từng tụ. DR71363 đạt **hình học dự kiến**, chưa chạy DRC. Kiểm spacing, marker, CBM, không routing dưới CTM, không VIA3 trực tiếp trên CBM; CTM density/fill/top die còn phải kiểm. Dư địa 17.558 µm² cho MIM bổ sung.

## 7. Đối chiếu Cadence / giới hạn

- Dựng leaf từ bảng sizing, đúng model N/P của CDF, W/L/m và cực bulk. Dùng cell budget theo mỗi neuron và guard trong mỗi crosspoint. Trích ký sinh đúng paired diffusion, không dùng AD/PD=0 để lấy PASS. GND pin nối đất; VSRC rail nội bộ chung, không cấp ngoài.
- ADE model libraries: bu40n1.mdl gốc + hai section bu40n1.skw đúng bảng. Kiểm bin hiệu dụng, chạy lại PVT trên Spectre APS; so DC/Q/AC, dấu update, 32 nhánh/guard/preset và ripple. Chạy DRC/LVS/PEX leaf rồi tile, đếm VIA4 và CTM.
- Việc còn mở: mô phỏng tích hợp bias Cadence gốc khi ramp và tải toàn chip, W_RST preset 32 CW lúc startup, pulse width 80/120 ns và các góc chéo supply/T độc lập, PEX VMEM đặc biệt margin SS 1,826 fF, tiêu chí undershoot, Monte Carlo/mismatch nếu PDK lab cấp, retention silicon có leakage MIM và ký sinh; power/routing toàn 960 crosspoint. Follower luôn bias thêm dòng tĩnh, chưa đo toàn chip. Không thay kết quả Stage A HOLD bằng kết quả mới.
- PASS_PRE trong Gate_summary.csv chỉ áp dụng bench/phương pháp ghi rõ; không phải PASS silicon hoặc Cadence. POST32 SS/FF phân rã kiểm như trên. Giữ HOLD cho physical sign-off và xung âm tức thời nếu phải bằng 0.

## 8. Hồ sơ và NDA

Bộ bàn giao gồm netlist circuit-only, MOS/MIM/LPPH sizing, manifest/hash, PVT, CTM, CSV số thực chạy, waveform, figure, script tự viết. Không chứa PDK/model/deck gốc hay chuyển đổi, SKILL, GDS, raw log hoặc tài khoản lab. Code nạp model từ archive có cấp quyền trong môi trường riêng. Phiên này chỉ đọc repo; không commit/push hoặc đưa PDK lên GitHub.

**Kết luận: chốt ứng viên schematic E để dựng trên Virtuoso, giữ nhãn PRE-DESIGN. Chờ sign-off Cadence Spectre + DRC/LVS/PEX.**
