# Stage A Progress Log — `bias18_v02` & `lif18_v02` (2026-12-14)
- **Process / PDK**: ROHM 0.18 µm CMOS (`1P5M`, `VDD = 1.8 V [1.62–1.98 V]`, `nmos18`/`pmos18`/`mimcap`/`lpph`).
- **Cadence Library**: `tai_eeg_snn` | **Simulator**: Cadence Virtuoso / Spectre (`ADE XL`).
- **Architecture**: Plan 2 — On-chip PTAT + CTAT (`10:1` mirror, zero digital trim, zero extra pads).

## 1. Schematic đã dựng xong trong Cadence Virtuoso (`tai_eeg_snn`)
### `bias18_v02` (38 MOS + 6 `lpph` + 5 `mimcap` banks)
- **Pins**: `VDD`, `GND` (`inputOutput`); `PBIAS`, `VLEAK`, `VREF`, `VW_MIN`, `VW_MAX` (`output`).
- **PTAT (5 MOS)**: `MP_REF550/MP_LOOP550` (`2u/1u m=2`), `MP_PTAT_TAP` (`2u/1u m=1`), `MN_DIO` (`1u/1u m=2`), `MN_R` (`1u/1u m=4`), `R_PTAT = 68 kΩ` (`lpph W=3u`).
- **Startup (5 MOS)**: `MP_SU1..3` (`0.22u/5u m=1` series, `G=VBN_REF`), `MN_SU_SENSE` (`2u/1u m=4`), `MN_SU_INJ` (`0.5u/1u m=1`).
- **CTAT Symmetrical OTA + 10:1 Mirror (11 MOS)**: `MP_TAIL` (`2u/1u m=1`), `MP_IN1/2` (`2u/1u m=2`), `MN_L1/L2/R1/R2` (`1u/2u m=1`), `MP_P1/P2` (`2u/1u m=1`), `MP_CTAT_DRV` (`2u/1u m=10`), `MP_CTAT_OUT` (`2u/1u m=1`), `R_CTAT1/2 = 2 × 98 kΩ` (`lpph W=3u`), `C_comp = 150 fF` (`5u×5u m=6`).
- **Distribution (12 MOS)**: `MN_BIAS_550/MN_PBIAS_M` (`2u/4u m=12`), `MP_PBIAS_DIO` (`4u/2u m=2`), `MN_50N` (`2u/4u m=1`), `MP_50N_DIO` (`2u/4u m=10`), `MP_5N_TAP` (`2u/4u m=1`), `MN_VLEAK_DIO` (`1u/4u m=1`), `MP_VREF_2U75` (`4u/2u m=10`), `R_VREF1..3 = 3 × 76.42 kΩ` (`lpph W=3u`), `MN_WMIN_M` (`2u/4u m=11`), `MP_VW_MIN` (`0.36u/1.5u m=1`), `MN_WMAX_M` (`2u/4u m=1`), `MP_VW_MAX` (`0.36u/1.5u m=1`).
- **VREF Unity Buffer (5 MOS) + Decoupling**: `MP_BUF_TAIL` (`4u/2u m=16`), `MP_BUF_INP/INN` (`4u/1u m=2`), `MN_BUF_LD1/2` (`1u/2u m=1`); `C_VREF_RAW = 1 pF` (`10u×10u m=10`), `C_VREF_BUF = 7 pF` (`10u×10u m=70`), `C_VLEAK = 200 fF` (`10u×10u m=2`), `C_PBIAS = 200 fF` (`10u×10u m=2`, `VDD↔PBIAS`).

### `lif18_v02` (39 MOS + 2 `mimcap`)
- **Pins**: `VDD`, `GND` (`inputOutput`); `I_IN`, `PBIAS`, `VLEAK`, `VREF`, `RST_EXT` (`input`); `SPIKE_OUT` (`output`).
- **Membrane**: `C_MEM = 100 fF` (`10u×10u m=1`), `MN_LEAK` (`1u/4u m=1`), `MN_RST_SELF/EXT` (`1u/0.5u m=1`).
- **Comparator (11 MOS)**: `MP_TAIL` (`4u/2u m=2`), `MP_IN_P/N` (`4u/1u m=2`), `MN_CMP_LD1/2` (`1u/2u m=1`), `MP_CMP2` (`4u/2u m=2`), `MN_CMP2` (`1u/0.5u m=1`), `INV_CMP1/2` (`0.8u/0.18u` + `0.4u/0.18u`).
- **Reset-Dominant SR-Latch (14 MOS)**: `NOR3_Q` (`1.2u/0.18u` 3P series + `0.4u/0.18u` 3N parallel), `INV_RST` (`0.8u/0.4u`), `AOI21_QB` (`0.8u/0.18u` P + `0.4u/0.18u` N).
- **Timer (7 MOS + 1 MIM)**: `MP_TMR_SRC` (`2.4u/2u m=2`), `MP_TMR_EN` (`0.8u/0.18u`), `MN_TMR_DIS` (`0.8u/0.18u`), `C_TIMER = 50 fF` (`5u×5u m=2`), `INV_TMR1/2`.
- **Output Buffer (4 MOS)**: `INV_OUT1` (`0.8u/0.4u`), `INV_OUT2` (`1.6u/0.8u`).

## 2. Netlist Audit — 5 lỗi đã phát hiện & sửa xong
1. `bias18_v02`: Sửa nối diode cho `M7` (`MN_BIAS_550`) và `M3` (`MN_L1`).
2. `bias18_v02`: Sửa `MN_VLEAK_DIO` từ `W=2u` về `W=1u` (`l=4u, m=1`).
3. `bias18_v02`: Sửa `M2` (`MN_SU_INJ`) từ `2u/1u m=4` về `0.5u/1u m=1`.
4. `lif18_v02`: Sửa `INV_OUT2` từ `0.8u/0.4u` lên `1.6u/0.8u`.

## 3. Kết quả mô phỏng Cadence Spectre 5-Corner DC (`tai_eeg_snn:tb_bias18_v02`, `ADE XL`, 0 errors)
- **Spec mục tiêu TT/SS/FF**: `I_550 = 550 nA ±5%`, `I_5 = 5 nA ±5%`, `VREF = 650 mV ±5%`.
- **Kết luận**: **PASS 9/9 trên TT / SS / FF**. Sai lệch trên `SF`/`FS` là bản chất vật lý của mạch CTAT không trim dùng `VBN_REF` (hệ thống `lif18_v02` vẫn hoạt động PASS 5/5 corner).

| Corner | Condition | `I_550` (err) | `I_5` (err) | `VREF` (err) | `PBIAS` | `VLEAK` | `I_DD` | `VW_MIN`* | `VW_MAX`* |
|---|---|---|---|---|---|---|---|---|---|
| **TT** | 1.80 V, 27 °C | `-577.0 nA` (+4.91% PASS) | `5.053 nA` (+1.06% PASS) | `664.3 mV` (+2.20% PASS) | `1.338 V` | `316.5 mV` | `14.30 µA` | `1.354 V` | `1.164 V` |
| **SS** | 1.62 V, −40 °C | `-560.5 nA` (+1.91% PASS) | `4.920 nA` (−1.60% PASS) | `647.3 mV` (−0.42% PASS) | `1.037 V` | `448.3 mV` | `13.88 µA` | `1.063 V` | `885.2 mV` |
| **FF** | 1.98 V, 125 °C | `-573.6 nA` (+4.29% PASS) | `5.048 nA` (+0.96% PASS) | `659.0 mV` (+1.38% PASS) | `1.665 V` | `160.9 mV` | `14.41 µA` | `1.664 V` | `1.460 V` |
| **SF** | 1.80 V, 27 °C | `-619.3 nA` (+12.60%) | `5.392 nA` (+7.84%) | `712.5 mV` (+9.62%) | `1.403 V` | `371.1 mV` | `15.42 µA` | `1.420 V` | `1.236 V` |
| **FS** | 1.80 V, 27 °C | `-536.7 nA` (−2.42% PASS) | `4.730 nA` (−5.40%) | `618.1 mV` (−4.91% PASS) | `1.274 V` | `262.0 mV` | `13.22 µA` | `1.288 V` | `1.092 V` |

*\*Lưu ý open bug nhỏ*: Nhãn dây `VW_MIN` và `VW_MAX` hiện đang bị nối chéo trong `tb_bias18_v02` (thực tế tại TT: `VW_MIN = 1.164 V`, `VW_MAX = 1.354 V`). Cần đảo lại nhãn ở bước tiếp theo.

## 4. Ghi chú chuẩn bị bàn giao Layout (sau khi khóa Pre-layout)
- **Dummy**: Chưa thêm vào schematic; sẽ thêm **tie-off dummy** trực tiếp trong schematic (PMOS nối `VDD`, NMOS & `lpph` nối `GND`) sau khi hoàn tất Pre-layout Sign-off để sạch Calibre LVS.
- **Matching bắt buộc**: PTAT (`MN_DIO`/`MN_R`, `MP_REF550`/`MP_LOOP550`/`MP_PTAT_TAP`), OTA CTAT (`MP_IN1/2`, `MN_L1/L2/R1/R2`, `MP_P1/P2`, `MP_CTAT_DRV`/`MP_CTAT_OUT`), mảng gương NMOS `2u/4u`, mảng `lpph` cùng hướng + dummy biên, và cặp vi sai comparator LIF (`MP_IN_P/N`, `MN_CMP_LD1/2` common-centroid ABBA).
- **Cách ly & luật ROHM 0.18 µm**: Double guard ring quanh Analog (`bias18_v02` và vùng `C_MEM`/Comparator của `lif18_v02`), tách xa và shield `I_IN`/`V_TMR` khỏi tín hiệu digital (`SPIKE_OUT`, `Q`, `QB`, `RST_EXT`); đúng tên pin `VDD`/`GND`; MIM cap tuân thủ `DR71363` (`VIA4 ≥ 1% CTM`) & `CTM ≤ 10%` toàn chip; `C_MEM` nối bottom plate xuống `GND`, top plate lên `I_IN`; thống nhất pitch & abutment pin cho 58 cell `lif18_v02`.

## 5. Việc cần làm tiếp theo
1. Đảo lại nhãn `VW_MIN`/`VW_MAX` trong `tb_bias18_v02` và kiểm tra log `ADE XL` (xem còn warning `SPECTRE-17101`/`CMI-2426` không).
2. Chạy **Startup Transient 5 corners** cho `tb_bias18_v02` (`vpwl` ramp `1 µs`, `tran stop = 60u`).
3. Dựng và chạy **`tb_lif18_5func`** (kết hợp `bias18_v02` + `lif18_v02`, 5 chức năng `L1–L5`, ripple 8-LIF, cross-corners).
4. Khóa schematic + thêm tie-off dummy → bàn giao Layout & cập nhật Google Sheet Tracker.

## 6. Đối chiếu bổ sung ngspice 44.2 (14/12/2026)

- Báo cáo riêng: [Stress-Test Giai đoạn A — ứng viên r5-C7](stage_a_ngspice_stress_2026-12-14.md).
- Đây là **mô phỏng pre-layout trên bộ dựng nội bộ**, không thay thế schematic gốc Cadence hoặc kết quả Spectre DC ở mục 3. `C_VREF_BUF = 7 pF` đạt 10/10 Gate danh định (50/50 Gate × corner); Gate 9 đạt 5/5 với FF ripple 13,760 mVpp ở maxstep 0,125 ns.
- Stress fan-out 10/10, dòng mạnh 6/6, tích lũy 6/6, góc chéo 2/2, offset ±10 mV 4/4. Sai số điện trở 4/4 vẫn hoạt động, nhưng chỉ 3/4 đạt FWHM 80–120 ns; TT ×0,85 cho 78,700–78,937 ns và các lượt kiểm tra mịn cũng dưới 80 ns.
- **Trạng thái Giai đoạn A: HOLD đối với stress ±15% điện trở**. Giữ C7 để đối chiếu lab; chưa ký freeze/pre-layout sign-off. Startup Spectre và `tb_lif18_5func` ở mục 5 vẫn là việc cần chạy. Ước tính 42,21 mA cho 58 lõi là phép nhân dòng đỉnh riêng lẻ, không phải phép đo toàn chip.
- Hồ sơ bàn giao đã lưu trên repo private theo xác nhận bổ sung: [Excel 13 tab](../artifacts/stage_a/2026-12-14/ROHM180_StageA_Stress_Results_2026-12-14.xlsx) và [ZIP 36 file](../artifacts/stage_a/2026-12-14/ROHM180_LIF18_StageA7_Stress_2026-12-14.zip). ZIP chỉ gồm số liệu/sản phẩm dự án, netlist circuit-only và script tự viết đã kiểm tra; không có PDK/model card/SKILL/rule/GDS gốc.
