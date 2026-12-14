# ROHM180 — Stress-Test Giai đoạn A (r5-C7)

**14/12/2026 (GMT+7), ngspice 44.2 / BSIM3.**

> **Phân loại bằng chứng:** số liệu mô phỏng ngspice 44.2 thực chạy ngày 14/12/2026 trên bộ dựng lại `bias18_v02 + lif18_v02_r5-C7`. Tài liệu này tách riêng với [nhật ký schematic và Spectre DC trên lab](stage_a_bias18_lif18_log_2026-12-14.md). Không phải kết quả `tb_lif18_5func` trên Spectre hay sign-off layout.


**Kết luận: 10/10 Gate danh định (50/50), HOLD stress 80–120 ns.** Tất cả chức năng được yêu cầu vẫn hoạt động; duy nhất TT × R=0,85 không đạt FWHM. Giữ nguyên INV_OUT2 và MN_RST_SELF. Không gọi kết quả này là sign-off Cadence hoặc silicon.


## Tóm tắt Gate và stress

| Nhóm | Kết quả | Trạng thái |
|---|---:|---|
| 10 Gate danh định, 5 corner | 50/50 | PASS |
| Gate 9, VREF ripple 8 LIF | 5/5 | PASS |
| Fan-out 100/200 fF | 10/10 | PASS |
| Dòng 500 nA/1 µA và ký sinh VMEM 50 fF | 6/6 | PASS |
| Tích lũy xung 200 nA | 6/6 | PASS |
| Hai góc chéo VDD × nhiệt độ | 2/2 | PASS |
| Sai số lpph đồng thời ±15% | 4/4 chức năng; 3/4 đạt FWHM | **HOLD — TT ×0,85** |
| Offset comparator ±10 mV | 4/4 (+ 2 ca đối chứng 0 mV) | PASS |

Giữ `C_VREF_BUF = 7 pF`, `INV_OUT2 = 1.6u/0.8u`, `MN_RST_SELF = 1u/0.5u`. Không coi ước tính dòng đỉnh 58 lõi là chứng nhận dòng đỉnh toàn chip.

## 1. Phiên bản và phương pháp

Chỉ C_VREF_BUF từ 6 lên 7 pF. So sánh 30 tổ hợp netlist, 1 thay đổi; 38 MOS bias/39 MOS LIF. Nguồn baseline trùng hash phiên r5 trước; vẫn là bộ dựng lại, chưa có harness r4 nguyên bản. Mô hình ROHM gốc giữ nguyên, chuyển cú pháp tương thích ngspice trong bộ nhớ. TT NT/PT 1,80 V 27°C; SS NS/PS 1,62 V −40°C; FF NF/PF 1,98 V 125°C; SF NS/PF và FS NF/PS 1,80 V 27°C. Không quét độc lập toàn VDD/T, mismatch, PEX hay Monte Carlo.

## 2. Gate 9, startup và PM

| Corner | PBIAS_8_mVpp | VLEAK_8_mVpp | VREF_8_mVpp | Tsettle_PBIAS_us | Tsettle_VLEAK_us | Tsettle_VREF_us | PM_held_deg | PM_released_deg | N8_FWHM_min_ns | N8_FWHM_max_ns | Gate_passes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 6.114 | 10.014 | 10.818 | 2.320 | 25.551 | 4.217 | 89.899 | 89.921 | 88.006 | 88.155 | 10 |
| SS | 5.151 | 9.030 | 8.504 | 2.763 | 32.893 | 4.471 | 90.106 | 90.121 | 84.945 | 85.168 | 10 |
| FF | 7.375 | 10.706 | 13.760 | 1.892 | 19.748 | 4.141 | 89.733 | 89.763 | 101.706 | 102.670 | 10 |
| SF | 6.370 | 9.889 | 11.869 | 2.126 | 26.085 | 4.004 | 89.869 | 89.895 | 95.228 | 95.515 | 10 |
| FS | 5.789 | 10.116 | 9.781 | 2.526 | 24.827 | 4.446 | 89.930 | 89.949 | 80.988 | 81.216 | 10 |

Đối chứng FF tại cùng maxstep 0,125 ns: r5 6 pF = 15,071 mVpp (FAIL), C7 7 pF = 13,760 mVpp (PASS), dự phòng khoảng 1,240 mV so với giới hạn 15 mVpp. FF tại maxstep 0,125 ns: 13,759776 mVpp; 0,0625 ns: 13,732542 mVpp; dung sai chặt 0,125 ns: 13,711831 mVpp. FS FWHM 8 LIF maxstep 0,0625 ns là 81,098–81,143 ns. Cả 5 corner startup 0→VDD trong 1 µs, reset nhả 40 µs, không spike giả, 8/8 phát đúng một spike sau kích. PM series voltage-injection ở gate MOS hồi tiếp âm, reset giữ và nhả. Gate 7–9 dùng guardrail VREF <15 mVpp; PBIAS/VLEAK báo đo, ngưỡng riêng harness gốc chưa tìm được. Chi tiết từng Gate có trong `csv/Gate50.csv` của gói ZIP bàn giao ở mục 8.

## 3. Fan-out

| Corner | C_LOAD_fF | Rise_max_ns | Fall_max_ns | FWHM_min_ns | FWHM_max_ns | Icore_peak_mA | Itotal_peak_mA | E_total_pJ | E_dynamic_pJ | Spec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 100 | 0.649 | 0.385 | 92.840 | 92.973 | 0.451 | 0.486 | 38.914 | 3.052 | PASS |
| TT | 200 | 1.274 | 0.750 | 92.730 | 92.766 | 0.460 | 0.477 | 39.232 | 3.376 | PASS |
| SS | 100 | 0.807 | 0.415 | 89.093 | 89.267 | 0.327 | 0.331 | 30.538 | 0.967 | PASS |
| SS | 200 | 1.583 | 0.808 | 88.951 | 89.028 | 0.315 | 0.356 | 30.800 | 1.230 | PASS |
| FF | 100 | 0.520 | 0.382 | 107.399 | 107.433 | 0.700 | 0.720 | 51.014 | 9.432 | PASS |
| FF | 200 | 1.016 | 0.736 | 107.315 | 107.390 | 0.715 | 0.719 | 51.403 | 9.824 | PASS |
| SF | 100 | 0.507 | 0.451 | 100.597 | 100.674 | 0.573 | 0.573 | 46.046 | 3.503 | PASS |
| SF | 200 | 0.992 | 0.882 | 100.604 | 100.801 | 0.580 | 0.588 | 46.384 | 3.828 | PASS |
| FS | 100 | 0.824 | 0.331 | 85.331 | 85.489 | 0.365 | 0.390 | 32.863 | 2.705 | PASS |
| FS | 200 | 1.616 | 0.638 | 85.111 | 85.243 | 0.368 | 0.384 | 33.188 | 3.029 | PASS |

10/10 PASS, không cần tăng INV_OUT2. Đo 10–90%/90–10% của rail, FWHM ở 50% VDD; h=0,0625 ns. Icore_peak lấy max I(V_LIF_RAIL) khi đang kích liên tục; P_total từ −VDD I(VSUP). Idle 2,4–2,9 µs; E_gross từ rising đầu tới rising cuối các pulse hoàn chỉnh chia số chu kỳ; E_dyn trừ idle. Fine 0,03125 ns FF 200 fF: 0,727685 mA core, rise 1,014754 ns, fall 0,734567 ns; FS 200 fF rise 1,615764 ns. 58×0,727685 ≈42,21 mA nếu các đỉnh trùng tuyệt đối, chưa gồm shared bias, synapse, điều khiển, IO. Không ký trần 50 mA toàn chip.

## 4. Dòng mạnh và tích lũy

| Corner | I_IN_nA | C_MEM_total_fF | Pulses | FWHM_min_ns | FWHM_max_ns | Period_mean_ns | VMEM_Qfall_abs_max_mV | VMEM_end_abs_max_mV | Undershoot_mV | Spec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 500 | 150 | 14 | 92.929 | 93.126 | 438.532 | 7.982 | 12.815 | -12.836 | PASS |
| TT | 1000 | 150 | 22 | 92.928 | 93.308 | 284.522 | 6.956 | 11.421 | -11.510 | PASS |
| SS | 500 | 150 | 15 | 89.138 | 89.440 | 417.123 | 7.841 | 10.637 | -10.844 | PASS |
| SS | 1000 | 150 | 23 | 89.124 | 89.613 | 271.288 | 7.011 | 9.359 | -9.770 | PASS |
| FF | 500 | 150 | 13 | 107.481 | 108.617 | 466.463 | 6.643 | 13.522 | -13.606 | PASS |
| FF | 1000 | 150 | 20 | 107.616 | 108.700 | 307.318 | 5.384 | 11.964 | -12.002 | PASS |

C_PAR_MEM = 50 fF song song C_MEM=100 fF; C_LOAD vẫn 20 fF (các stress không quy định tải dùng tải baseline). Các ca cắt cuối xung được chạy dài thêm đến sau reset, không lấy xung chưa hoàn tất. CMP_DIG/Q/timer/output rising 1:1. Tất cả 6/6 đạt; giữ MN_RST_SELF 1/0,5 µm. |VMEM_end|max là worst-case cả Q-fall và SPIKE-fall; undershoot min trong reset và 20ns sau Q-fall.

### Tích lũy xung

| Corner | C_PAR_MEM_fF | Pulses_to_first_spike | Input_indices_of_spikes | Inter_spike_input_pulses | FWHM_min_ns | FWHM_max_ns | VMEM_end_abs_max_mV | Spec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 0 | 7 | 7, 14, 21 | 7, 7 | 93.087 | 93.272 | 17.989 | PASS |
| TT | 50 | 9 | 9, 18 | 9 | 93.098 | 93.275 | 13.990 | PASS |
| SS | 0 | 7 | 7, 14, 21 | 7, 7 | 89.107 | 89.274 | 15.475 | PASS |
| SS | 50 | 9 | 9, 17 | 8 | 89.427 | 89.500 | 11.777 | PASS |
| FF | 0 | 7 | 7, 14, 21 | 7, 7 | 107.691 | 107.913 | 18.906 | PASS |
| FF | 50 | 9 | 9, 18 | 9 | 107.656 | 107.656 | 15.021 | PASS |

24 xung PWL 200nA, width ở 50%=100ns, period 500ns, cạnh 1ns. 6/6 PASS: 7 xung đầu với tụ rời 100fF, 9 xung với tụ 150fF. `csv/Stair_steps.csv` trong gói ZIP bàn giao ở mục 8 chứa giá trị VMEM trước/cuối mỗi input pulse.

## 5. Góc chéo và L2

| Corner | VDD_V | T_C | VREF_mV | I550_reference_nA | I550_replica_nA | I5_nA | FWHM_min_ns | FWHM_max_ns | VMEM_end_abs_max_mV | Undershoot_mV | Startup_40us | Spec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SS125 | 1.620 | 125 | 643.549 | 532.969 | 555.984 | 4.735 | 88.856 | 88.898 | 14.809 | -15.506 | PASS | PASS |
| FFm40 | 1.980 | -40 | 719.126 | 523.432 | 612.233 | 5.299 | 94.910 | 95.137 | 18.317 | -18.658 | PASS | PASS |

I550 reference = I(VPT)+I(VCT); I550 replica = |ID(MN_PBIAS_M)|; I5 = |ID(MN_VLEAK_DIO)|, không tự coi tên nhánh là giá trị chính xác. Hai góc chéo 1 LIF dùng C_LOAD=100 fF, kích 100nA. Cả hai chạy DC rail ổn định và ramp thực 40us, PASS chức năng. Không áp đặt một giới hạn dòng bias mới.

| VMEM_force_V | I_MN_LEAK_nA | I_total_leaving_VMEM_nA | I5_Ndiode_nA |
| --- | --- | --- | --- |
| 0.100 | 4.721 | 4.776 | 4.735 |
| 0.200 | 4.730 | 4.787 | 4.735 |
| 0.300 | 4.738 | 4.797 | 4.735 |
| 0.400 | 4.747 | 4.807 | 4.735 |
| 0.500 | 4.755 | 4.817 | 4.735 |
| 0.600 | 4.764 | 4.827 | 4.735 |

| Charge_current_nA | Charge_duration_ns | Decay_start_us | Decay_stop_us | VMEM_start_mV | VMEM_end_mV | I_MN_LEAK_mean_nA | I_C100f_dVdt_nA | Unintended_spikes | Spec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100.000 | 371.597 | 3.394 | 3.594 | 196.788 | 191.496 | 4.757 | 2.646 | 0 | PASS |

L2 SS125: đo DC từng OP cưỡng bức VMEM, sau đó decay transient dưới ngưỡng trên mạch thật. I=C_MEM·−dV/dt chỉ với tụ rời 100fF là dòng biểu kiến, không bằng dòng MOS bởi tổng điện dung nội tại và dòng động. Không suy PEX từ phép này.

## 6. Sai số điện trở và comparator offset

| Corner | R_scale | VREF_mV | I550_reference_nA | I550_replica_nA | I5_nA | FWHM_min_ns | FWHM_max_ns | VMEM_end_abs_max_mV | Startup_40us | Functional | Spec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | 0.850 | 665.602 | 618.664 | 672.947 | 5.762 | 78.700 | 78.937 | 17.883 | PASS | PASS | FAIL |
| TT | 1.150 | 655.247 | 448.153 | 489.400 | 4.193 | 107.514 | 107.746 | 17.545 | PASS | PASS | PASS |
| SS | 1.150 | 639.061 | 444.109 | 479.117 | 4.096 | 102.217 | 102.483 | 15.200 | PASS | PASS | PASS |
| FF | 0.850 | 661.604 | 619.163 | 664.928 | 5.784 | 89.529 | 89.789 | 18.926 | PASS | PASS | PASS |

R_PTAT, hai R_CTAT và ba R_VREF đều nhân cùng hệ số; đây là perturbation testbench của các giá trị R hiệu dụng, không sửa PDK. Mạch chức năng 4/4. TT −15% lỗi width: tại 0,25ns sau ramp 78,700–78,937ns; tại 0,0625ns rail ổn định 78,580–78,677ns; tight 78,476–78,477ns. HOLD nếu giữ yêu cầu 80–120ns tại sai số R.

| Corner | Offset_mV | Vtrip_static_mV | Delta_Vtrip_mV | DC_bracket_width_mV | Vtrip_dynamic_mean_mV | FWHM_min_ns | FWHM_max_ns | Single_spikes | Spec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TT | -10 | 650.040 | -10.002 | 0.023 | 701.112 | 93.006 | 93.431 | 1 | PASS |
| TT | 0 | 660.043 | 0.000 | 0.023 | 711.406 | 92.996 | 93.321 | 1 | PASS |
| TT | 10 | 670.045 | 10.002 | 0.023 | 721.700 | 93.038 | 93.121 | 1 | PASS |
| SS | -10 | 630.196 | -10.002 | 0.023 | 677.589 | 89.393 | 89.637 | 1 | PASS |
| SS | 0 | 640.199 | 0.000 | 0.023 | 687.856 | 89.259 | 89.441 | 1 | PASS |
| SS | 10 | 650.201 | 10.002 | 0.023 | 698.122 | 89.194 | 89.488 | 1 | PASS |

Offset chỉ là V_OFF DC nối tiếp gate ML_IN_P (alias MP_IN_P). Full .dc sweep chạy quá lâu nên ngừng các ca sweep chưa hoàn thành, thay bằng DC OP bracket/bisection (độ rộng kẹp <0,023mV), và transient thực cho 6 ca cả train và single-shot. 4/4 offset ±10mV đạt, 2 ca offset=0 đối chứng. Không lẫn ngưỡng động khi CMP chuyển trạng thái với Vtrip static.

## 7. Kiểm tra bổ sung

| Check | Corner | Maxstep_ns | VREF_mVpp | FWHM_min_ns | FWHM_max_ns | Icore_peak_mA | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8 LIF step refinement | FF | 0.06250 | 13.732542 | 101.701 | 101.828 | N/A | same candidate and tolerance |
| 8 LIF step refinement | FS | 0.06250 | 9.785811 | 81.098 | 81.143 | N/A | same candidate and tolerance |
| 8 LIF tighter tolerance | FF | 0.12500 | 13.711831 | 101.393 | 101.569 | N/A | reltol 1e-5 |
| 200 fF edge refinement | FF | 0.03125 | N/A | 107.089 | 107.163 | 0.727685 | rise 1.014754 ns; fall 0.734567 ns |
| 200 fF edge refinement | FS | 0.03125 | N/A | 85.015 | 85.078 | 0.394280 | rise 1.615764 ns; fall 0.635414 ns |
| R × 0.85 steady state | TT | 0.06250 | N/A | 78.580 | 78.677 | N/A | standard tolerance |
| R × 0.85 steady state | TT | 0.06250 | N/A | 78.476 | 78.477 | N/A | tighter tolerance |

## 8. Hồ sơ và NDA

CSV chứa số đo đầy đủ, trace các ca trọng yếu, script tái lập và netlist circuit-only. Không xuất model card gốc/chuyển đổi, PDK, raw log hoặc thông tin lab. Phiên mô phỏng ban đầu không commit/push. Theo xác nhận bổ sung của người thực hiện, repo **private** lưu workbook và gói ZIP bàn giao đã kiểm tra: CSV/waveform số liệu do dự án tạo, đồ thị, netlist circuit-only và script tự viết. Không chứa PDK, model card gốc/chuyển đổi, SKILL, rule deck, GDS hay raw simulator log; script tái lập chỉ nạp archive được cấp phép tại môi trường riêng. Cảnh báo model-check có trong log riêng, không tự sửa card. Chỉ hai phương án testbench ngoài baseline (R scale và offset) theo yêu cầu, không thay mạch sản xuất. Bản C7 giữ nguyên; nếu 80–120ns là yêu cầu tại R ±15%, phải xử lý timer-bias/tolerance ở một revision riêng trước khi freeze. Có thể mang ứng viên lên lab để đối chiếu Spectre nhưng không tô xanh stress toàn bộ.

### Hồ sơ bàn giao và fingerprint

- SHA-256 mã dựng baseline của dự án: `71a5b1132e2e4664e4d58b0d6020be4644366d186e4c6879af49a3d66540feb7`
- Fingerprint archive/model nguồn có trong hồ sơ gốc để đối chiếu tính toàn vẹn; không chứa file archive hoặc model card.
- Workbook 13 tab: [ROHM180_StageA_Stress_Results_2026-12-14.xlsx](../artifacts/stage_a/2026-12-14/ROHM180_StageA_Stress_Results_2026-12-14.xlsx). SHA-256: `5ec3bd54dd399cdea082ee2134ff9baaa76ea55ad8c6eda30533a248358aa2ba`.
- Báo cáo gốc: `STAGE_A7_STRESS_REPORT_2026-12-14.md`, có trong ZIP; bản Markdown này phân tách rõ kết quả ngspice và Spectre.
- Gói bàn giao 36 file: [ROHM180_LIF18_StageA7_Stress_2026-12-14.zip](../artifacts/stage_a/2026-12-14/ROHM180_LIF18_StageA7_Stress_2026-12-14.zip). SHA-256: `b31a0bd4675afb91a1ea6391eb32451caafe0d0f16671065e34e2939579b5c07`.
- Xác minh ZIP mở được, CRC PASS; workbook trong ZIP trùng byte với workbook riêng. Cả hai file đã được kiểm tra trước khi đưa lên repo.



Bộ tái lập đã được kiểm tra 70/70 tổ hợp deck danh định và stress tạo ra byte-identical so với mã thực chạy (so sánh fingerprint nội bộ).
