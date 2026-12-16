# Stage B · Sign-off Cadence Spectre · Synapse–LIF và STDP 384 fF

16/12/2026 · Cadence Virtuoso / Spectre ADE XL · thư viện `tai_eeg_snn` · ROHM 0,18 µm

**Sign-off schematic 5/5 PVT cho bốn core cell.** `bias18_v02` và `lif18_v02` kế thừa hồ sơ Stage A. `syn18_v02` đạt trên testbench ghép 32 synapse với `syn18_current_budget` và LIF. `stdp18_v02` đạt trên testbench cell ở cấu hình chốt `CW = 384 fF` và `MW_isodum W/L = 440 nm/1,50 µm`. Các bảng Spectre dưới đây ghi số đọc ADE XL do nhóm lab cung cấp cho lượt này. [Hồ sơ Spectre Stage A](../stage_a_bias18_lif18/STAGE_A_SPECTRE_SIGNOFF_2026-12-15.md)

| PVT | Cặp góc N/P | VDD (V) | Nhiệt độ (°C) |
|---|---|---:|---:|
| TT | NT/PT | 1.80 | 27 |
| SS | NS/PS | 1.62 | −40 |
| FF | NF/PF | 1.98 | 125 |
| SF | NS/PF | 1.80 | 27 |
| FS | NF/PS | 1.80 | 27 |

## 1. Spectre · `tb_syn_lif_coupled`

`Interactive.1` · `tran = 55 µs` · 0 lỗi · **PASS 5/5**. DUT gồm `32 × syn18_v02` trên `I_SYN<0:31>`, `syn18_current_budget`, `lif18_v02` và `bias18_v02`.

| PVT | `SPIKE_IDLE_MAX` | `VMEM_IDLE_MAX` | `VMEM_MIN` (mV) | `SPIKE_T1` (µs) | `SPIKE_FWHM1` (ns) | `SPIKE_ACT_MAX` (V) | Kết quả |
|---|---:|---:|---:|---:|---:|---:|---|
| TT | 10.03 nV | 466.4 µV | −56.56 | 46.09 | 93.28 | 1.808 | PASS |
| SS | 9.203 nV | 348.1 µV | −41.45 | 45.65 | 88.46 | 1.631 | PASS |
| FF | 1.88 µV | 4.598 mV | −71.99 | 46.14 | 106.6 | 1.984 | PASS |
| SF | 29.04 nV | 493.9 µV | −60.31 | 46.10 | 101.1 | 1.809 | PASS |
| FS | 5.886 nV | 483.4 µV | −52.62 | 45.68 | 85.26 | 1.808 | PASS |

FWHM xung đầu nằm trong khoảng **85,26–106,6 ns**. FF cho `VMEM_MIN` thấp nhất (**−71,99 mV**) và hai chỉ số idle lớn nhất.

## 2. Spectre · `tb_stdp18_v02`

`CW = 384 fF` từ `6 × 64 fF` (`m = 6` trong Cadence), `tran = 100 µs`, `maxstep = 5 ns`.

### Baseline `Interactive.0` · `MW_isodum W/L = 220 nm/380 nm`

| PVT | `VW_INIT` | `DV_LTP` (mV) | `DV_LTD` (mV) | `DV_LEARN_OFF` (mV) | `VW_HOLD` | `DRIFT_20U` (µV) |
|---|---:|---:|---:|---:|---:|---:|
| TT | 1.289 V | −78.18 | +72.30 | +29.15 | 1.313 V | 364.1 |
| SS | 986.2 mV | −36.24 | +40.77 | +11.41 | 1.003 V | 303.8 |
| FF | 1.611 V | −118.4 | +101.9 | +45.14 | 1.641 V | 417.3 |
| SF | 1.370 V | −97.84 | +88.56 | +39.81 | 1.401 V | 347.7 |
| FS | 1.211 V | −59.03 | +56.30 | +20.29 | 1.229 V | 378.7 |

### Cấu hình chốt `Interactive.1` · `MW_isodum W/L = 440 nm/1,50 µm`

0 lỗi · **PASS 5/5**.

| PVT | `VW_INIT` | `DV_LTP` (mV) | `DV_LTD` (mV) | `DV_LEARN_OFF` (mV) | `VW_HOLD` | `DRIFT_20U` (µV) | Kết quả |
|---|---:|---:|---:|---:|---:|---:|---|
| TT | 1.289 V | −71.18 | +69.27 | +15.42 | 1.303 V | 360.0 | PASS |
| SS | 986.0 mV | −32.53 | +39.63 | +5.536 | 999.2 mV | 302.0 | PASS |
| FF | 1.610 V | −107.9 | +96.61 | +21.13 | 1.621 V | 420.4 | PASS |
| SF | 1.369 V | −90.05 | +84.68 | +21.75 | 1.386 V | 344.5 | PASS |
| FS | 1.210 V | −53.09 | +54.17 | +10.13 | 1.222 V | 374.0 | PASS |

Mức chênh biên độ LTP/LTD ở TT giảm từ 5,88 xuống **1,91 mV** (`|DV_LTP|/|DV_LTD| = 1,028` sau tối ưu). `DRIFT_20U` của cấu hình chốt nằm trong khoảng **302,0–420,4 µV**. Bước dương `DV_LEARN_OFF` sau tối ưu lớn nhất ở SF (**+21,75 mV**).

### So sánh `DV_LEARN_OFF` giữa hai lượt

Mức giảm tính theo độ lớn của bước nhảy giữa hai lượt.

| PVT | `Interactive.0`, 220 nm/380 nm (mV) | `Interactive.1`, 440 nm/1,50 µm (mV) | Giảm (mV) | Giảm (%) |
|---|---:|---:|---:|---:|
| TT | +29.15 | +15.42 | 13.73 | 47.10 |
| SS | +11.41 | +5.536 | 5.874 | 51.48 |
| FF | +45.14 | +21.13 | 24.01 | 53.19 |
| SF | +39.81 | +21.75 | 18.06 | 45.37 |
| FS | +20.29 | +10.13 | 10.16 | 50.07 |

`DV_LEARN_OFF` giảm ở cả 5 góc, trong khoảng **45,37–53,19%**. Ba góc SS, FF và FS giảm trên 50%. Các phép đo baseline Spectre có cùng bậc độ lớn với bước khoảng 31 mV đã thấy trong sweep ngspice dùng kích thước cũ. Spectre đo trên testbench cell. Sweep ngspice trước đó dùng các trạng thái khởi tạo và cạnh LEARN lập trình ở đầu mảng. [Báo cáo sweep trước tối ưu](GPT_FIX_VERIFY_A2_LEARN_CW384_2026-12-16.md)

## 3. Kiểm tra tương thích · ngspice 44.2 trên mạng mini

Các deck kiểm chứng cục bộ sinh từ Stage C dùng `CW = 6 × 64 fF` và `MW_isodum W/L = 440 nm/1,50 µm` cho cả 60 crosspoint của mạng `18 → 4 → 4 → 2`. Kiểm tra deck xác nhận hai thay đổi này trên cả năm góc. Các phép đo dùng lịch ba cặp lớp 0/lớp 1, bốn burst/mẫu train, 16 burst/mẫu inference và `trtol=1`. Bước cực đại là 30 ns ở vùng yên với điểm chia bổ sung quanh cạnh điều khiển. Thời gian mô phỏng đến 0,7 µs sau cửa sổ chấm mẫu cuối. [Mã nguồn Stage C dùng làm cơ sở](../stage_c_mini_4layer/build_snn_18_4_4_2.py)

Số góc phân loại đúng cả hai mẫu đổi từ 5/5 với dummy cũ xuống 2/5 với dummy mới. 5/5 góc có 0 false spike trước READY. Bộ đếm OUT của cả hai mẫu giữ nguyên ở 1/5 góc so với CW 384 fF với dummy cũ. Bước LEARN-off giảm ở 5/5 góc. Mẫu lớp 0 chưa đạt ở TT, FF, SF.

| PVT | False spike trước READY | `ΔVW` LTP / LTD (mV) | Lớp 0 `(OUT0, OUT1)` | Lớp 1 `(OUT0, OUT1)` | Đúng / 2 | `VMEM_min` (mV) | FWHM (ns) | Max \|`ΔVW_off`\| cũ → mới (mV) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TT | 0 | -47.827 / +16.149 | (1, 2) | (1, 3) | 1/2 | -26.905 | 90.90–100.64 | 34.839 → 22.310 |
| SS | 0 | -40.616 / +20.306 | (3, 2) | (2, 3) | 2/2 | -39.156 | 86.88–138.75 | 12.078 → 6.699 |
| FF | 0 | -52.710 / +21.169 | (0, 0) | (0, 1) | 1/2 | -36.926 | 104.77–115.22 | 67.409 → 45.474 |
| SF | 0 | -47.580 / +16.265 | (0, 1) | (1, 2) | 1/2 | -44.223 | 99.31–104.72 | 48.871 → 32.825 |
| FS | 0 | -47.908 / +15.607 | (3, 1) | (1, 3) | 2/2 | -39.831 | 84.80–91.22 | 23.897 → 14.407 |

`ΔVW` LTP/LTD dùng cực trị thay đổi thuần trong pha học trên 60 trọng số. `ΔVW_off` của mini là hiệu giữa 3 ns trước và 25 ns sau lệnh tắt LEARN_EN, lấy độ lớn lớn nhất trong 60 trọng số. Cột cũ và mới cùng dùng CW 384 fF, lịch huấn luyện và điều kiện đo. `VMEM_min` tính trên 10 neuron từ 100 ns trước lệnh bật LEARN_EN đến hết mô phỏng. FWHM lấy trên các spike từ đầu pha học, đo ở mức 50% VDD. Hai mẫu chẩn đoán được chấm theo neuron OUT có nhiều spike hơn trong cửa sổ quan sát.

### Kiểm tra độ nhạy bước thời gian tại TT và FF

Giữ cùng mạch, lịch và solver. Giảm `tmax` từ 30 xuống 15 ns ở TT và FF để kiểm tra lại hai kết quả suy luận đầu tiên chưa đạt.

| PVT | `tmax` (ns) | False spike trước READY | Lớp 0 `(OUT0, OUT1)` | Lớp 1 `(OUT0, OUT1)` | Đúng / 2 | Max \|`ΔVW_off`\| (mV) |
|---|---:|---:|---:|---:|---:|---:|
| TT | 15 | 0 | (1, 2) | (1, 3) | 1/2 | 22.313 |
| FF | 15 | 0 | (0, 0) | (0, 1) | 1/2 | 45.463 |

TT và FF cho cùng bộ đếm OUT ở 30 và 15 ns. Mẫu lớp 0 tại TT nghiêng về OUT1 (1, 2). Tại FF, cả hai OUT giữ bộ đếm 0 cho mẫu lớp 0. Kết quả hồi quy Stage C vì vậy vẫn là 2/5 góc phân loại đúng cả hai mẫu.

Cadence sign-off trong hồ sơ này áp dụng cho hai testbench cell/mạch ghép ở phần 1–2. Mạng mini ngspice kiểm tra việc đồng bộ hai tham số đã chốt và hồi quy chức năng. Để định lượng mức khớp dạng sóng giữa hai simulator, cần chạy cùng netlist, ký sinh thiết bị và stimulus rồi so theo cùng cửa sổ đo.

## 4. Kết luận chốt baseline Stage C

**Baseline Stage C đã chốt** dùng `CW = 384 fF` (`6 × 64 fF`), `MW_isodum W/L = 220 nm/380 nm` và `VINIT` danh định cho cả năm góc. Mạng mini `18 → 4 → 4 → 2` đạt **5/5 PVT** trong ngspice 44.2 sau ba cặp học. Ở mỗi góc, baseline phân loại đúng cả hai mẫu và có 0 false spike trước READY. [Bảng kết quả baseline](GPT_FIX_VERIFY_A2_LEARN_CW384_2026-12-16.md#c-cw-384-ff-trên-mạng-mini)

| PVT | Lớp 0 `(OUT0, OUT1)` | Lớp 1 `(OUT0, OUT1)` | Kết quả |
|---|---:|---:|---|
| TT | (2, 1) | (1, 2) | PASS |
| SS | (3, 2) | (2, 3) | PASS |
| FF | (1, 0) | (0, 1) | PASS |
| SF | (1, 0) | (0, 1) | PASS |
| FS | (2, 1) | (1, 3) | PASS |

Với `MW_isodum = 440n/1.5u` và `VINIT` danh định, cả lượt ba cặp lẫn lượt bốn cặp đều đạt 2/5 PVT. Lượt ba cặp dùng trim tại writer đạt 5/5 PVT với TT −11,5 mV, SS 0 mV, FF −20 mV, SF −15 mV và FS 0 mV.

Quyết định baseline áp dụng cho mạng mini Stage C. Kết quả sign-off Spectre `Interactive.1` ở mục 2 dùng `MW_isodum = 440n/1.5u` trên testbench cell.
