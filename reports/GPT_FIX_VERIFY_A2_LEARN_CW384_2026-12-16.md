# Xác minh A2, LEARN tắt và CW 384 fF · ROHM 180 nm

16/12/2026 · ngspice 44.2 · full-chip 144 → 32 → 16 → 10

## Tóm tắt

- A2 · Root, G0 và rail LIF đều vào dải ±1 mV trước 40 µs ở 10/10 tổ hợp PVT–C_wire.
- LEARN · tr/tf 0,5 ns, Δt 10 ns cho 39.36 mA theo sweep bank, Q dư 45 mA bằng 0 và |ΔVW_off| tới 31.45 mV. Mô phỏng dùng cạnh lập trình ở đầu mảng. Driver vật lý và độ ổn định trọng số vẫn cần xác minh.
- CW 384 fF · 5/5 góc chạy đủ ba cặp phân loại đúng cả hai mẫu, tổng 0 false spike trước READY. CTM danh định là 9,0871% trước MIM decap và 9,1658% với một MIM 5 pF.

## Nguồn và cấu hình

- Nguồn nhánh main tại [3fd8602b6f34](https://github.com/ctw-design-team/eeg-snn-rohm-spectre/commit/3fd8602b6f347f2365ce153b9c43afd3e92ea295). Dùng nguyên cell Bias/LIF C7 và Synapse/STDP Rev E trên repo theo xác nhận khớp schematic trước đó. Sweep CW tạo bản test chỉ loại unit MIM thứ bảy. [Bias/LIF C7](https://github.com/ctw-design-team/eeg-snn-rohm-spectre/blob/3fd8602b6f347f2365ce153b9c43afd3e92ea295/stage_b_syn18_stdp18_revE/package/reference/lif18_v02_r5_C7_reconstruction.spice) · [Rev E](https://github.com/ctw-design-team/eeg-snn-rohm-spectre/blob/3fd8602b6f347f2365ce153b9c43afd3e92ea295/stage_b_syn18_stdp18_revE/package/ROHM180_syn18_stdp18_v02.spice)
- Dùng topology và stimulus từ Stage C, đối chiếu kết quả với báo cáo baseline. Hai model ROHM được xác minh hash qua bộ nạp Stage C và dùng trong môi trường riêng. [Stage C](https://github.com/ctw-design-team/eeg-snn-rohm-spectre/blob/3fd8602b6f347f2365ce153b9c43afd3e92ea295/stage_c_mini_4layer/build_snn_18_4_4_2.py) · [Baseline trước bản vá](https://github.com/ctw-design-team/eeg-snn-rohm-spectre/blob/3fd8602b6f347f2365ce153b9c43afd3e92ea295/reports/GPT_VLEAK_AND_FF_PEAK_CHECK_2026-12-16.md)

| Góc | Section N/P | VDD (V) | T (°C) |
| --- | --- | --- | --- |
| TT | NT/PT | 1.80 | 27 |
| SS | NS/PS | 1.62 | -40 |
| FF | NF/PF | 1.98 | 125 |
| SF | NS/PF | 1.80 | 27 |
| FS | NF/PS | 1.80 | 27 |

## A. A2_buf_lif với nhánh LIF riêng

Nguồn ramp 0→VDD trong 1 µs. Đúng 11 OTA 5 MOS dùng lại từ Stage C. Ngõ ra OTA Stage 1 mang C_wire 0,5 hoặc 2,0 pF và lái 8 đệm nhóm, một đệm WTA/adaptation và một đệm 58 LIF. VLEAK gốc chỉ lái ngõ vào PMOS của OTA Stage 1 trong DUT. Fixture dùng 63 ref theo nhóm 8/8/8/8/8/8/8/7, 192 trace PRE, 58 trace POST, và 58 LIF ở trạng thái reset. Một reference bank chung cấp các ref trong fixture. Tụ dây đã chuyển khỏi VLEAK gốc, so với cấu hình baseline có tụ dây tại rail gốc. Nhánh WTA mang 16 adaptation và 128 shunt, giữ ngõ điều khiển ở trạng thái yên.

Đã có 10/10 tổ hợp với cặp transient đủ mốc. Có 10/10 tổ hợp mà root, G0 và rail LIF đều ở trong dải ±1 mV tại 40 µs và đã vào ổn định trước mốc đó.

DC lấy từ .op của chính deck. t±1 mV là thời điểm vào và ở trong dải đến 90 µs trong lượt không reset. Lượt còn lại kích đồng thời 32 trace thuộc 8 ref của G0, tâm cạnh lên 45 µs và độ rộng 100 ns. Trừ dạng sóng không reset trước khi đo mVpp trong 8 µs từ cạnh lên. Dư 150 ns có dấu, đo sau tâm cạnh xuống. Bước cực đại vùng yên 55 ns ở TT/SS/FF và 100 ns ở SF/FS. Hai cạnh reset có điểm chia 0,5 ns.

| PVT | Cwire (pF) | t root (µs) | t G0 (µs) | t LIF (µs) | Δ40 root (mV) | Δ40 G0 (mV) | Δ40 LIF (mV) | KB root (mVpp) | KB G0 (mVpp) | Dư root (mV) | Dư G0 (mV) | Offset S1 (mV) | Offset G0 (mV) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 0.5 | 16.93 | 18.33 | 17.66 | 0.160 | 0.126 | 0.125 | 0.085 | 1.672 | 0.020 | 0.030 | 1.257 | 2.503 |
| TT | 2.0 | 23.48 | 18.92 | 18.32 | 0.158 | 0.127 | 0.125 | 0.085 | 2.734 | 0.020 | 0.022 | 1.257 | 2.503 |
| SS | 0.5 | 23.79 | 24.50 | 24.34 | 0.131 | 0.104 | 0.103 | 0.038 | 1.951 | 0.013 | 0.023 | 1.250 | 2.489 |
| SS | 2.0 | 23.15 | 24.42 | 24.03 | 0.127 | 0.103 | 0.102 | 0.035 | 1.751 | 0.014 | 0.022 | 1.250 | 2.489 |
| FF | 0.5 | 25.61 | 12.34 | 11.44 | 0.292 | 0.176 | 0.174 | 0.108 | 3.075 | 0.030 | 0.042 | 1.643 | 3.264 |
| FF | 2.0 | 25.61 | 13.57 | 12.63 | 0.291 | 0.179 | 0.177 | 0.104 | 0.328 | 0.030 | 0.037 | 1.643 | 3.264 |
| SF | 0.5 | 17.94 | 18.61 | 18.47 | 0.096 | 0.073 | 0.072 | 0.116 | 3.824 | 0.022 | 0.023 | 1.318 | 2.625 |
| SF | 2.0 | 17.61 | 18.48 | 18.34 | 0.094 | 0.073 | 0.072 | 0.111 | 4.618 | 0.022 | 0.015 | 1.318 | 2.625 |
| FS | 0.5 | 26.51 | 19.93 | 16.99 | 0.265 | 0.209 | 0.207 | 0.062 | 0.203 | 0.018 | 0.028 | 1.238 | 2.466 |
| FS | 2.0 | 27.08 | 24.08 | 20.78 | 0.264 | 0.212 | 0.210 | 0.061 | 0.908 | 0.019 | 0.022 | 1.238 | 2.466 |

### Thời gian trace

Đo thời gian từ nhả reset đến VALID qua 50% VDD theo cạnh xuống. So sánh G0 với hai nhánh PRE/POST có cùng MOS Rev E và bốn leaf mỗi ref, cấp VLEAK từ bản sao unity lý tưởng của rail gốc. Khoảng G0 là min–max của 24 PRE hoặc 8 POST. Đây là thời gian hiệu dụng của cửa sổ trace, đối chiếu với mục tiêu khoảng 5 µs.

| PVT | Cwire (pF) | Trace | τ chuẩn 0 offset (µs) | τ G0 (µs) | Δτ G0 − chuẩn (ns) | Số trace đo được |
| --- | --- | --- | --- | --- | --- | --- |
| TT | 0.5 | PRE | 7.028 | 6.597–6.597 | -431.0 đến -431.0 | 24/24 |
| TT | 0.5 | POST | 7.047 | 6.606–6.606 | -440.9 đến -440.9 | 8/8 |
| TT | 2.0 | PRE | 7.031 | 6.599–6.599 | -432.5 đến -432.5 | 24/24 |
| TT | 2.0 | POST | 7.048 | 6.608–6.608 | -440.5 đến -440.5 | 8/8 |
| SS | 0.5 | PRE | 8.136 | 7.608–7.608 | -527.5 đến -527.5 | 24/24 |
| SS | 0.5 | POST | 8.136 | 7.609–7.609 | -527.3 đến -527.3 | 8/8 |
| SS | 2.0 | PRE | 8.142 | 7.601–7.601 | -541.2 đến -541.2 | 24/24 |
| SS | 2.0 | POST | 8.143 | 7.608–7.608 | -534.6 đến -534.6 | 8/8 |
| FF | 0.5 | PRE | 5.045 | 4.714–4.714 | -330.7 đến -330.7 | 24/24 |
| FF | 0.5 | POST | 5.047 | 4.716–4.716 | -331.2 đến -331.2 | 8/8 |
| FF | 2.0 | PRE | 5.046 | 4.715–4.715 | -330.2 đến -330.2 | 24/24 |
| FF | 2.0 | POST | 5.048 | 4.717–4.717 | -330.7 đến -330.7 | 8/8 |
| SF | 0.5 | PRE | 6.904 | 6.482–6.482 | -422.2 đến -422.2 | 24/24 |
| SF | 0.5 | POST | 6.905 | 6.485–6.485 | -420.6 đến -420.6 | 8/8 |
| SF | 2.0 | PRE | 6.887 | 6.478–6.478 | -409.3 đến -409.3 | 24/24 |
| SF | 2.0 | POST | 6.888 | 6.481–6.481 | -407.8 đến -407.8 | 8/8 |
| FS | 0.5 | PRE | 7.229 | 6.763–6.763 | -466.5 đến -466.5 | 24/24 |
| FS | 0.5 | POST | 7.230 | 6.763–6.763 | -466.5 đến -466.5 | 8/8 |
| FS | 2.0 | PRE | 7.230 | 6.763–6.763 | -466.7 đến -466.7 | 24/24 |
| FS | 2.0 | POST | 7.230 | 6.764–6.764 | -466.6 đến -466.6 | 8/8 |

Root vào dải ±1 mV trong 16.93–27.08 µs. Khi reset 32 trace, kickback lớn nhất là 0.116 mVpp ở root và 4.618 mVpp ở G0. Dư lớn nhất trên root/G0 sau 150 ns là 0.042 mV. Khoảng τ G0 toàn sweep là 4.714–7.609 µs. Mốc thời gian trace ở SS dài hơn mục tiêu danh định 5 µs.

Đối chiếu thêm bằng hai rail DC cứng, cùng PBIAS/VREF, ref PRE/POST và số leaf. Lượt này chỉ thay đổi VLEAK từ DC root sang DC G0 để cô lập tác động của offset.

| Góc | Trace | Offset thử (mV) | τ DC root (µs) | τ DC G0 (µs) | Δτ (ns) |
| --- | --- | --- | --- | --- | --- |
| TT | PRE | 2.503 | 7.004 | 6.582 | -422.5 |
| TT | POST | 2.503 | 7.012 | 6.588 | -423.8 |
| SS | PRE | 2.489 | 8.124 | 7.590 | -534.0 |
| SS | POST | 2.489 | 8.124 | 7.589 | -535.4 |
| FF | PRE | 3.264 | 5.164 | 4.840 | -323.6 |
| FF | POST | 3.264 | 5.165 | 4.841 | -324.3 |
| SF | PRE | 2.625 | 6.912 | 6.485 | -426.7 |
| SF | POST | 2.625 | 6.922 | 6.493 | -428.5 |
| FS | PRE | 2.466 | 7.267 | 6.825 | -442.4 |
| FS | POST | 2.466 | 7.269 | 6.826 | -443.7 |

## B. LEARN tắt tại FF

DUT dùng CW 384 fF. Điểm làm việc yên trước khi LEARN tắt, không có PRE ngoài đang đổi mức. Ba tầng có 288/512/160 crosspoint. Khởi tạo ba mức VW 1,51/1,56/1,61 V trong vùng ghi. tr/tf là thời gian 10–90% của LEARN và LEARNB tại đầu mảng. Với ba tầng, tâm cạnh là 0/Δt/2Δt theo thứ tự L1→L2, L2→L3 và L3→L4. Hai rail điều khiển đều có tải dây giả định 10 fF trên mỗi crosspoint, theo mô hình Stage C.

Nguồn PWL lập trình cạnh ở đầu vào mảng. I_VDD tính dòng VDD của DUT cộng phần dương của dòng cấp vào hai rail LEARN/LEARNB. Cách này đưa điện tích nạp tải vào ngân sách. Crowbar, ký sinh và trở kháng của repeater CMOS vật lý cần một mạch driver cụ thể. Q dư là diện tích phần I_VDD vượt 45 mA. Số MIM lý tưởng là ceil(Q lớn nhất của một khoảng vượt ngưỡng / 0,25 pC) với 5 pF và droop 50 mV.

∆VW_off lấy trị tuyệt đối lớn nhất trên các VW từ 4 ns trước đến 20 ns sau tâm cạnh tại từng tầng, lấy hiệu hai thời điểm. Cột excursion là độ lệch tức thời lớn nhất trong cùng cửa sổ. FWHM dùng nửa phần đỉnh cao hơn nền của cửa sổ đo.

| tr/tf (ns) | Δt (ns) | L2→L3 | I đỉnh (mA) | FWHM (ns) | Q dư 45 (pC) | Số MIM 5 pF | max \|ΔVW_off\| (mV) | Peak \|ΔVW\| (mV) | Nguồn waveform |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.2 | 0 | 512 | 165.486 | 0.250 | 24.1026 | 97 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.2 | 0 | 2×256 | 165.486 | 0.250 | 24.1026 | 97 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.2 | 10 | 512 | 90.610 | 0.250 | 8.9107 | 34 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.2 | 10 | 2×256 | 53.137 | 0.250 | 0.7498 | 2 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.2 | 15 | 512 | 90.582 | 0.250 | 8.9038 | 34 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.2 | 15 | 2×256 | 53.137 | 0.250 | 0.7437 | 2 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.2 | 20 | 512 | 90.566 | 0.250 | 8.8998 | 34 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.2 | 20 | 2×256 | 53.137 | 0.250 | 0.7419 | 2 | 28.360 | 28.355 | Bank nhân theo tầng |
| 0.5 | 0 | 512 | 69.397 | 0.625 | 10.9392 | 44 | 31.453 | 31.448 | Bank nhân theo tầng |
| 0.5 | 10 | 512 | 39.362 | 0.625 | 0.0000 | 0 | 31.453 | 31.448 | Bank nhân theo tầng |
| 0.5 | 15 | 512 | 39.332 | 0.625 | 0.0000 | 0 | 31.453 | 31.448 | Bank nhân theo tầng |
| 0.5 | 20 | 512 | 39.315 | 0.625 | 0.0000 | 0 | 31.453 | 31.448 | Bank nhân theo tầng |
| 1.0 | 0 | 512 | 38.178 | 1.250 | 0.0000 | 0 | 35.763 | 35.758 | Bank nhân theo tầng |
| 1.0 | 10 | 512 | 22.955 | 1.250 | 0.0000 | 0 | 35.763 | 35.758 | Bank nhân theo tầng |
| 1.0 | 15 | 512 | 22.925 | 1.250 | 0.0000 | 0 | 35.763 | 35.758 | Bank nhân theo tầng |
| 1.0 | 20 | 512 | 22.908 | 1.250 | 0.0000 | 0 | 35.763 | 35.758 | Bank nhân theo tầng |
| 2.0 | 0 | 512 | 22.474 | 2.500 | 0.0000 | 0 | 42.213 | 42.210 | Bank nhân theo tầng |
| 2.0 | 10 | 512 | 14.473 | 2.500 | 0.0000 | 0 | 42.213 | 42.210 | Bank nhân theo tầng |
| 2.0 | 15 | 512 | 14.443 | 2.500 | 0.0000 | 0 | 42.213 | 42.210 | Bank nhân theo tầng |
| 2.0 | 20 | 512 | 14.425 | 2.500 | 0.0000 | 0 | 42.213 | 42.210 | Bank nhân theo tầng |

Bảng dùng waveform từng tầng tại Δt=0, dịch theo tâm cạnh lệnh rồi cộng với nhánh chung. Dòng đầu mảng được giữ tại mức nền giữa các khoảng dịch. Kịch bản chia L2→L3 dùng hai phần bằng nhau và bốn mốc cách Δt. Bài chạy trực tiếp áp lịch trễ vào deck trên là phép đối chiếu ảnh hưởng của tải dùng chung.

### Đối chiếu điện học 960 writer

Trong mỗi tầng, các writer cùng seed được gộp bằng hệ số nhánh song song của MOS và CW để biểu diễn 960 writer theo phân bố 288/512/160. Mỗi nhánh dùng đúng transistor và 6 unit CW của writer Rev E. Giữ PRE/POST tĩnh và đặt các reference FF ở đầu writer. Bài này đo ảnh hưởng nội tại của writer cộng điện dung dây tính theo 960 điểm. Dòng của guard, synapse và trace được quan sát trong bảng bank.

| tr/tf (ns) | Δt (ns) | L2→L3 chia | tmax (ns) | I đỉnh (mA) | FWHM (ns) | Q dư 45 (pC) | Số MIM 5 pF | Khoảng ΔVW_off (mV) | VW sau lớn nhất (V) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.2 | 0.0 | False | 0.08 | 157.731 | 0.250 | 16.7479 | 67 | 26.680 đến 29.061 | 1.639064 |
| 0.2 | 0.0 | True | 0.08 | 157.731 | 0.250 | 16.7475 | 67 | 26.680 đến 29.061 | 1.639064 |
| 0.2 | 10.0 | False | 0.08 | 84.193 | 0.250 | 3.7197 | 9 | 26.680 đến 29.064 | 1.639069 |
| 0.2 | 10.0 | True | 0.08 | 47.322 | 0.250 | 0.0231 | 1 | 26.680 đến 29.066 | 1.639073 |
| 0.2 | 15.0 | False | 0.08 | 84.170 | 0.250 | 3.7149 | 15 | 26.680 đến 29.064 | 1.639071 |
| 0.2 | 15.0 | True | 0.08 | 47.322 | 0.250 | 0.0231 | 1 | 26.680 đến 29.062 | 1.639071 |
| 0.2 | 20.0 | False | 0.08 | 84.162 | 0.250 | 3.7118 | 9 | 26.680 đến 29.064 | 1.639072 |
| 0.2 | 20.0 | True | 0.04 | 47.344 | 0.250 | 0.0232 | 1 | 26.691 đến 29.074 | 1.639086 |
| 0.2 | 20.0 | True | 0.08 | 47.322 | 0.250 | 0.0231 | 1 | 26.680 đến 29.062 | 1.639072 |
| 0.5 | 0.0 | False | 0.08 | 63.175 | 0.625 | 2.0769 | 8 | 29.544 đến 32.167 | 1.642170 |
| 0.5 | 10.0 | False | 0.04 | 33.756 | 0.625 | 0.0000 | 0 | 29.603 đến 32.245 | 1.642251 |
| 0.5 | 10.0 | False | 0.08 | 33.748 | 0.625 | 0.0000 | 0 | 29.544 đến 32.179 | 1.642184 |
| 0.5 | 15.0 | False | 0.08 | 33.718 | 0.625 | 0.0000 | 0 | 29.544 đến 32.172 | 1.642179 |
| 0.5 | 20.0 | False | 0.08 | 33.714 | 0.625 | 0.0000 | 0 | 29.544 đến 32.178 | 1.642187 |
| 1.0 | 0.0 | False | 0.08 | 31.691 | 1.250 | 0.0000 | 0 | 33.575 đến 36.615 | 1.646618 |
| 1.0 | 10.0 | False | 0.04 | 16.968 | 1.250 | 0.0000 | 0 | 33.657 đến 36.706 | 1.646712 |
| 1.0 | 10.0 | False | 0.08 | 16.967 | 1.250 | 0.0000 | 0 | 33.575 đến 36.626 | 1.646631 |
| 1.0 | 15.0 | False | 0.08 | 16.941 | 1.250 | 0.0000 | 0 | 33.575 đến 36.623 | 1.646628 |
| 1.0 | 20.0 | False | 0.08 | 16.929 | 1.250 | 0.0000 | 0 | 33.575 đến 36.625 | 1.646634 |
| 2.0 | 0.0 | False | 0.08 | 16.325 | 2.500 | 0.0000 | 0 | 39.567 đến 43.323 | 1.653326 |
| 2.0 | 10.0 | False | 0.08 | 8.785 | 2.500 | 0.0000 | 0 | 39.567 đến 43.327 | 1.653333 |
| 2.0 | 15.0 | False | 0.08 | 8.750 | 2.500 | 0.0000 | 0 | 39.567 đến 43.328 | 1.653335 |
| 2.0 | 20.0 | False | 0.08 | 8.742 | 2.500 | 0.0000 | 0 | 39.567 đến 43.327 | 1.653336 |

### Mảng tương đương 960 crosspoint có guard và synapse

Điều kiện đồng nhất trong mỗi nhóm seed cho phép gộp 960 crosspoint với hệ số nhánh song song chính xác. Bài này dùng cả clip guard, writer và synapse ở từng crosspoint. Reference FF cố định, VMEM ở mức yên, E/OK ở trạng thái hết timeout. Hai rail điều khiển có tải dây như sweep chính. Phần đổi trạng thái trace và tương tác bias dùng chung được kiểm riêng trong sweep bank.

| tr/tf (ns) | Δt (ns) | L2→L3 chia | tmax (ns) | I đỉnh (mA) | FWHM (ns) | Q dư 45 (pC) | Số MIM 5 pF | max \|ΔVW_off\| (mV) | VW sau lớn nhất (V) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.2 | 0.0 | False | 0.05 | 158.331 | 0.250 | 17.0140 | 69 | 28.108 | 1.638110 |
| 0.2 | 0.0 | True | 0.05 | 158.331 | 0.250 | 17.0136 | 69 | 28.108 | 1.638110 |
| 0.2 | 10.0 | False | 0.05 | 85.086 | 0.250 | 4.0388 | 16 | 28.109 | 1.638115 |
| 0.2 | 10.0 | True | 0.05 | 48.409 | 0.250 | 0.0460 | 1 | 28.109 | 1.638116 |
| 0.2 | 15.0 | False | 0.05 | 85.058 | 0.250 | 4.0320 | 16 | 28.109 | 1.638116 |
| 0.2 | 15.0 | True | 0.05 | 48.409 | 0.250 | 0.0460 | 1 | 28.109 | 1.638118 |
| 0.2 | 20.0 | False | 0.05 | 85.047 | 0.250 | 4.0294 | 16 | 28.109 | 1.638117 |
| 0.2 | 20.0 | True | 0.05 | 48.409 | 0.250 | 0.0460 | 1 | 28.109 | 1.638120 |
| 0.5 | 0.0 | False | 0.05 | 64.145 | 0.625 | 2.4149 | 9 | 31.128 | 1.641130 |
| 0.5 | 10.0 | False | 0.025 | 34.899 | 0.625 | 0.0000 | 0 | 31.209 | 1.641214 |
| 0.5 | 10.0 | False | 0.05 | 34.945 | 0.625 | 0.0000 | 0 | 31.129 | 1.641135 |
| 0.5 | 15.0 | False | 0.05 | 34.915 | 0.625 | 0.0000 | 0 | 31.129 | 1.641136 |
| 0.5 | 20.0 | False | 0.05 | 34.904 | 0.625 | 0.0000 | 0 | 31.129 | 1.641138 |
| 1.0 | 0.0 | False | 0.05 | 32.839 | 1.250 | 0.0000 | 0 | 35.460 | 1.645463 |
| 1.0 | 10.0 | False | 0.025 | 18.211 | 1.250 | 0.0000 | 0 | 35.496 | 1.645501 |
| 1.0 | 10.0 | False | 0.05 | 18.199 | 1.250 | 0.0000 | 0 | 35.462 | 1.645468 |
| 1.0 | 15.0 | False | 0.05 | 18.164 | 1.250 | 0.0000 | 0 | 35.462 | 1.645469 |
| 1.0 | 20.0 | False | 0.05 | 18.152 | 1.250 | 0.0000 | 0 | 35.463 | 1.645471 |
| 2.0 | 0.0 | False | 0.05 | 17.574 | 2.500 | 0.0000 | 0 | 41.888 | 1.651891 |
| 2.0 | 10.0 | False | 0.05 | 10.063 | 2.500 | 0.0000 | 0 | 41.888 | 1.651893 |
| 2.0 | 15.0 | False | 0.05 | 10.021 | 2.500 | 0.0000 | 0 | 41.888 | 1.651895 |
| 2.0 | 20.0 | False | 0.05 | 10.007 | 2.500 | 0.0000 | 0 | 41.888 | 1.651896 |

Ở tr/tf 0,5 ns và Δt 10 ns, giảm tmax từ 0,05 xuống 0,025 ns cho 34.945 → 34.899 mA và |ΔVW_off| 31.129 → 31.209 mV. Q dư bằng 0 ở cả hai lượt.

Ở 0,2 ns, Δt 20 ns và chia L2→L3 thành 2×256, mảng crosspoint vẫn đạt đỉnh 48.409 mA. Phép tính điện tích cần 1 MIM 5 pF lý tưởng cho xung vượt ngưỡng, còn đỉnh đo trên nguồn lý tưởng vẫn cao hơn 45 mA.

Đối chiếu riêng bằng cách khai triển 960 writer thành instance riêng, giữ reference FF và tải dây giống bài writer. Bảng dùng cùng định nghĩa dòng và ΔVW.

| tr/tf (ns) | Δt (ns) | tmax (ns) | I đỉnh (mA) | Q dư 45 (pC) | max \|ΔVW_off\| (mV) |
| --- | --- | --- | --- | --- | --- |
| 0.5 | 10.0 | 0.35 | 33.739 | 0.0000 | 32.137 |

Các lượt mở rộng thành 960 crosspoint với toàn bộ kết nối phụ chưa cho waveform hoàn chỉnh do hội tụ transient. Kết luận ở phần B dựa vào sweep bank, mảng tương đương song song và lượt khai triển đủ 960 writer. Số MIM dùng mô hình điện tích lý tưởng. Kiểm tra trực tiếp droop và dòng đỉnh sau decap cần driver và mạng cấp nguồn tương ứng.

Ứng viên tr/tf 0,5 ns và Δt 10 ns cho 39.362 mA theo sweep bank. Q dư 45 mA bằng 0 trong fixture này. Bước ΔVW_off vẫn cỡ 31.453 mV. Trong mô hình writer riêng, ba seed giữ thứ tự. Seed cao nhất có thể lên 1,64225 V so với VWRITE_HI fixture 1,64153 V, lớn hơn khoảng 0,72 mV. Ở các cạnh chậm hơn, bước VW tăng. Có thể chọn thông số này cho thử driver tích hợp. Độ ổn định trọng số trong toàn mảng vẫn cần xác minh với driver đó.

## C. CW 384 fF trên mạng mini

Topology, mask và lịch học lấy từ Stage C trên main. Phép thử dùng W_RST, học xen kẽ lớp 0 và lớp 1 rồi inference hai mẫu. Lịch chuẩn Stage C dùng ba cặp lớp 0 và lớp 1, bốn burst mỗi mẫu train và 16 burst mỗi mẫu inference. Giữ các khoảng nghỉ giữa mẫu, kết thúc mô phỏng sau cửa sổ chấm mẫu cuối 0,7 µs. Bảng chính dùng ba cặp học. Cả hai giá trị CW dùng cùng topology mini và lịch. CW 384 fF bỏ đúng unit 64 fF thứ bảy trong bản test. Phân loại dựa vào neuron OUT có nhiều spike hơn trong cửa sổ chấm. Nếu hòa thì mẫu đó chưa đạt.

False spike đếm đến lúc READY lên. ∆VW LTP/LTD là min/max thay đổi thuần trong pha học trên 60 trọng số. LTP có dấu âm theo quy ước VW của writer Rev E. VMEM_min lấy trên 10 neuron từ 100 ns trước khi LEARN lên đến hết mô phỏng. FWHM dùng giao điểm 50% VDD của các spike từ đầu pha học. Bảng giữ nguyên phương án mini Stage C cho so sánh CW. Phân phối VLEAK full-chip và cạnh LEARN lập trình được đánh giá ở các test khác.

| PVT | CW (fF) | Cặp học | False spike | LTP (mV) | LTD (mV) | Lớp 0 (OUT0, OUT1) | Lớp 1 (OUT0, OUT1) | Inference | VMEM_min (mV) | FWHM (ns) | max \|ΔVW_off\| (mV) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 384 | 3 | 0 | -37.768 | 18.097 | (2, 1) | (1, 2) | Đúng 2/2 | -44.193 | 91.46–100.23 | 34.839 |
| SS | 384 | 3 | 0 | -33.077 | 16.425 | (3, 2) | (2, 3) | Đúng 2/2 | -19.081 | 86.10–91.41 | 12.078 |
| SS | 448 | 3 | 0 | -32.557 | 14.373 | (3, 2) | (2, 3) | Đúng 2/2 | -30.836 | 88.15–122.59 | 10.337 |
| FF | 384 | 3 | 0 | -39.066 | 25.195 | (1, 0) | (0, 1) | Đúng 2/2 | -37.611 | 104.65–116.11 | 67.409 |
| FF | 448 | 3 | 0 | -38.414 | 21.580 | (1, 0) | (0, 1) | Đúng 2/2 | -37.505 | 103.85–119.09 | 58.155 |
| SF | 384 | 3 | 0 | -34.498 | 19.150 | (1, 0) | (0, 1) | Đúng 2/2 | -44.759 | 99.27–106.11 | 48.871 |
| FS | 384 | 3 | 0 | -39.590 | 16.933 | (2, 1) | (1, 3) | Đúng 2/2 | -43.284 | 84.04–90.85 | 23.897 |

| Góc | CW (fF) | t cuối (µs) | tmax (ns) | Solver | L1→L2 LTP / LTD (mV) | L2→L3 LTP / LTD (mV) | L3→L4 LTP / LTD (mV) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 384 | 183.28 | 30.0 | klu | -13.099 / 4.110 | -11.181 / 4.112 | -37.768 / 18.097 |
| SS | 384 | 183.28 | 30.0 | klu | -8.336 / 4.898 | -6.827 / 4.699 | -33.077 / 16.425 |
| SS | 448 | 183.28 | 30.0 | klu | -7.589 / 4.256 | -6.089 / 4.096 | -32.557 / 14.373 |
| FF | 384 | 183.28 | 30.0 | klu | -16.764 / 5.430 | -15.307 / 5.434 | -39.066 / 25.195 |
| FF | 448 | 183.28 | 30.0 | klu | -15.714 / 4.742 | -14.134 / 4.746 | -38.414 / 21.580 |
| SF | 384 | 183.28 | 30.0 | klu | -14.865 / 3.631 | -13.034 / 3.634 | -34.498 / 19.150 |
| FS | 384 | 183.28 | 30.0 | klu | -10.970 / 4.588 | -9.623 / 4.590 | -39.590 / 16.933 |

So sánh ghép cặp dưới đây lấy 384 trừ 448, cùng số cặp học, solver và tmax.

| Góc | Cặp học | Solver | tmax (ns) | Chênh LTP (mV) | Chênh LTD (mV) | Chênh VMEM_min (mV) | Chênh max \|ΔVW_off\| (mV) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SS | 3 | klu | 30.0 | -0.520 | 2.051 | 11.755 | 1.741 |
| FF | 3 | klu | 30.0 | -0.652 | 3.615 | -0.106 | 9.254 |

Ở SS và FF, CW 384 và 448 fF cho cùng bộ đếm OUT ở cả hai mẫu. Ở FF, CW 384 fF cho |ΔVW_off| lớn nhất 67,409 mV trong lịch mini Stage C, cao hơn 448 fF 9,254 mV. Số đo này dùng trạng thái sau học và cạnh LEARN gốc của mini, nên thuộc một phép đo riêng với các seed và cạnh lập trình của phần B.

### Đối chiếu sau một cặp học

Các lượt này dùng cùng PVT và mask với lịch ba cặp, thay đổi số cặp. Phân loại hòa được tính như một mẫu chưa đạt.

| Góc | CW (fF) | Lớp 0 (OUT0, OUT1) | Lớp 1 (OUT0, OUT1) | Số đúng / 2 | False spike |
| --- | --- | --- | --- | --- | --- |
| FF | 384 | (0, 0) | (0, 0) | 0 | 0 |
| FF | 448 | (0, 0) | (0, 0) | 0 | 0 |
| FS | 384 | (2, 1) | (2, 2) | 1 | 0 |
| SF | 384 | (1, 0) | (0, 1) | 2 | 0 |
| SS | 384 | (2, 2) | (2, 2) | 0 | 0 |
| SS | 448 | (2, 2) | (3, 2) | 0 | 0 |
| TT | 384 | (2, 1) | (1, 1) | 1 | 0 |

### Ngân sách CTM đối chiếu với FRAME_R4250.gds

Đọc GDS ở workspace riêng. Polygon biên die trong hierarchy frame cho kích thước 2,520 × 2,520 µm, mẫu số 6,350,400 µm². Giới hạn 10% là 635.040 µm². Mục tiêu 9,5% là 603.288 µm². Frame cung cấp hình học die và có 0 hình CTM. Diện tích SNN ở bảng là tổng MIM danh định. Đo CTM hình học, fill và DRC cần GDS đã ghép layout DUT.

Dùng 1 fF/µm² từ sizing Stage B. C_WB, C_TR, C_TV, C_TIMER và Bias18 đã có trong bảng Rev E. Cộng riêng XSTR và CA_mem lấy từ Stage C. C_LOAD và C_PAR của fixture, C_wire và tải dây LEARN là mô hình tải, ngân sách dưới đây áp dụng cho các tụ MIM triển khai.

| Hạng mục | CTM (µm²) |
| --- | --- |
| CW 384 | 368,640 |
| Synapse C_WB | 15,360 |
| Trace C_TR | 64,000 |
| Trace C_TV | 9,000 |
| LIF C_MEM | 5,800 |
| LIF C_TIMER | 2,900 |
| Bias18 | 8,550 |
| 30 ref bank | 57,600 |
| 63 trace ref | 24,192 |
| XSTR_H1 | 12,800 |
| XSTR_H2 | 6,880 |
| CA_mem | 1,344 |

| Số MIM 5 pF bổ sung | CTM (µm²) | CTM trên CHIP (%) | Dư tới 9,5% (µm²) |
| --- | --- | --- | --- |
| 0 | 577,066 | 9.0871 | 26,222 |
| 1 | 582,066 | 9.1658 | 21,222 |
| 2 | 587,066 | 9.2446 | 16,222 |
| 3 | 592,066 | 9.3233 | 11,222 |
| 4 | 597,066 | 9.4020 | 6,222 |
| 5 | 602,066 | 9.4808 | 1,222 |
| 6 | 607,066 | 9.5595 | -3,778 |

