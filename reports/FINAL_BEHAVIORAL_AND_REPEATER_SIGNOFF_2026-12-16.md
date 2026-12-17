# ROHM 180 nm · Baseline silicon, repeater LEARN và đánh giá hành vi 0–9

16/12/2026 · Ngspice 44.2 cho repeater · Mạng hành vi 144–32–16–10

**Baseline silicon duy nhất** dùng `CW = 384 fF` (`m = 6`), `MW_isodum W/L = 220 nm/380 nm` và `VINIT` danh định. Cadence Spectre `Interactive.0` đạt 5/5 PVT theo xác nhận của nhóm lab. Stage C mini đạt 5/5 PVT trên hai mẫu sau ba cặp học và 0 xung giả trước READY. CTM danh định của baseline là **9,087%**, hoặc **9,166%** với dự phòng MIM 5 pF. Kết quả `440n/1.5u` và chẩn đoán H2 im xung ở TT, FF và SF được giữ tại hồ sơ Stage B/C. [Kết luận Stage B/C](CADENCE_STAGE_B_COUPLED_AND_STDP_SIGNOFF_2026-12-16.md#4-kết-luận-chốt-baseline-silicon-stage-bc)

## 1. Repeater vật lý · LEARN-off tại FF

`stdp18_ctrl` phát cạnh từ lệnh `LEARN_EN`. Hai tầng trễ mắc nối tiếp, mỗi tầng dùng R **24 kΩ**, C **450 fF** và hai inverter phục hồi mức. Mỗi tap tạo `LEARN` và `LEARNB` bổ sung tại cụm lái cục bộ, với tải cổng lấy từ transistor của writer. Ba nhánh ứng với 288, 512 và 160 crosspoint. Ngân sách dây danh định là **10 fF/crosspoint/rail**, tương đương **2,88 / 5,12 / 1,60 pF** trên mỗi rail theo nhánh. [Script kiểm chứng](../stage_c_mini_4layer/verify_learn_repeater_ff.py)

Nguồn đo **1,98 V**, nhiệt độ **125 °C**. PRE/POST ở trạng thái tĩnh, READY ở mức cao và reset tắt. Testbench khởi tạo ba mức `VW` là 1,51 V, 1,56 V, 1,61 V. Các rail khởi tạo và bias của fixture dùng mức DC FF từ bench trước. Dòng nguồn `I_VDD` đo qua `VSUP`. `Q_excess` tích phân phần dương của `I_VDD − 45 mA` từ 1 ns trước lệnh tắt LEARN đến cuối lượt đo. Kết quả áp dụng cho biến thiên nguồn của sự kiện LEARN-off trước layout. [Điều kiện tham chiếu FF](GPT_FIX_VERIFY_A2_LEARN_CW384_2026-12-16.md#b-learn-tắt-tại-ff)

**PASS cho xung tắt LEARN ở FF.** Mắc tường minh 960 `crosspoint18_v02`, gồm writer, clip guard và synapse, cho **26,35 mA** ở bước 50 ps và **26,25 mA** ở 25 ps. `Q_excess = 0 pC` ở cả hai lượt. Đỉnh lớn nhất có khoảng cách **18,65 mA** tới ngưỡng. Sai lệch đỉnh khi giảm một nửa bước là 0,10 mA. Điểm làm việc giữ PRE/POST tĩnh và VMEM ở 0 V để đo riêng sự kiện bus, với nguồn bias ngoài được giữ ở mức FF.

| Fixture | Bước tối đa (ps) | Tụ dây (fF/crosspoint/rail) | `I_VDD_peak` (mA) | `Q_excess` (pC) |
|---|---:|---:|---:|---:|
| 960 crosspoint tường minh | 50 | 10 | 26,348 | 0 |
| 960 crosspoint tường minh | 25 | 10 | 26,249 | 0 |
| 960 crosspoint tường minh, tăng tải dây | 50 | 15 | 23,963 | 0 |
| 960 writer tường minh | 50 | 10 | 25,024 | 0 |
| 960 writer tường minh | 25 | 10 | 25,045 | 0 |

Ở lượt 960 writer 25 ps, cộng phần dòng dương từ các nguồn tham chiếu ngoài VSUP đưa đỉnh lên 25,046 mA. Lượt 960 crosspoint 25 ps có đỉnh riêng của khối điều khiển và driver là **13,781 mA**. Bước `VW` lớn nhất trong chín node lưu là **43,76 mV**. Ở lượt tăng tải dây, sườn bus dài hơn và đỉnh nguồn vẫn dưới giới hạn.

| Nhánh | `t50 LEARN` (ns) | `t50 LEARNB` (ns) | Sườn LEARN / LEARNB, 10–90% (ns) | Trễ với nhánh trước, LEARN / LEARNB (ns) |
|---|---:|---:|---:|---:|
| L1→L2, 288 | 26,092 | 26,043 | 1,066 / 2,060 | — |
| L2→L3, 512 | 36,109 | 36,039 | 1,067 / 2,044 | 10,017 / 9,996 |
| L3→L4, 160 | 45,734 | 45,671 | 0,985 / 1,906 | 9,624 / 9,632 |

Mốc thời gian lấy từ đầu transient của lượt 25 ps, với lệnh bắt đầu tắt ở 25 ns. Độ lệch cạnh 50% lớn nhất giữa hai rail cùng nhánh khoảng **70 ps**. LEARN đi xuống và LEARNB đi lên.

### Kích thước đưa vào Layout Handoff

Kích thước là W/L của **mỗi đơn vị MOS** tính bằng µm. `m` là hệ số song song khi mô phỏng. Hai rail dùng chung tap trước khi tách cực tính tại đầu mỗi nhánh.

| Khối | NMOS W/L | PMOS W/L | `m` |
|---|---:|---:|---:|
| Launch inverter 0 và inverter phục hồi đầu tiên của mỗi tầng RC | 0,44/0,18 | 0,66/0,18 | 1 |
| Launch inverter 1, inverter phục hồi thứ hai và inverter tạo tap bù | 0,88/0,18 | 1,32/0,18 | 1 |
| Predriver của từng rail | 1,76/0,18 | 2,64/0,18 | 1 |
| Final driver `LEARN` | 1,76/0,18 | 2,64/0,18 | 5 / 9 / 3 |
| Final driver `LEARNB` | 1,76/0,18 | 5,28/0,18 | 5 / 9 / 3 |

`m = 5 / 9 / 3` ứng với 288 / 512 / 160 crosspoint. Giữ đích 24 kΩ và 450 fF mỗi tầng khi quy đổi sang linh kiện layout. Nếu hai tụ trễ được triển khai bằng MIM, phần bổ sung danh định là **900 µm²**. CTM gồm tụ trễ là **9,101%**, hoặc **9,180%** với dự phòng MIM 5 pF. Các tỷ lệ dùng diện tích die 6.350.400 µm² và mật độ MIM danh định 1 fF/µm². PEX sẽ xác định ký sinh dây, RC trễ và đỉnh dòng sau layout. [Ngân sách CTM](GPT_FIX_VERIFY_A2_LEARN_CW384_2026-12-16.md#ngân-sách-ctm-đối-chiếu-với-frame_r4250gds)

## 2. Hiệu chuẩn và đánh giá 10 chữ số

| PVT | `I_STRONG` (nA) | `I_WEAK` (nA) | `RATIO_SW` | FWHM đo (ns) | FWHM mô hình (ns) | `DV_LTP` (mV) | `DV_LTD` (mV) | `DRIFT_20U` (µV) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TT | 170,0 | 14,76 | 11,52× | 93,28 | 100 | −78,18 | +72,30 | 364,1 |
| SS | 167,2 | 15,37 | 10,88× | 88,46 | 80 | −36,24 | +40,77 | 303,8 |
| FF | 165,5 | 14,47 | 11,44× | 106,6 | 100 | −118,4 | +101,9 | 417,3 |
| SF | 160,6 | 13,69 | 11,73× | 101,1 | 100 | −97,84 | +88,56 | 347,7 |
| FS | 180,4 | 16,13 | 11,19× | 85,26 | 80 | −59,03 | +56,30 | 378,7 |

Mô hình nội suy dòng theo hiệu lực synapse giữa hai đầu đo và ánh xạ hiệu lực tăng sang `VW` giảm cho PMOS. Dòng ở điểm giao có đấu nối dùng mức yếu đo được khi hiệu lực về 0. FWHM lượng tử theo tick 20 ns, với biên reset hai tick của mô hình. Biên độ STDP chuẩn hóa theo dải bias `VW_MIN/MAX` tại `CW = 384 fF`; phép replay có hệ số học và soft bound. Tỷ lệ dòng lấy theo nhãn góc của lab. [Spectre Syn18](../stage_b_syn18_stdp18_revE/SYN18_V02_SPECTRE_SIGNOFF_2026-12-15.md) · [Spectre LIF ghép và STDP baseline](CADENCE_STAGE_B_COUPLED_AND_STDP_SIGNOFF_2026-12-16.md) · [Rail bias Stage A](../stage_a_bias18_lif18/STAGE_A_SPECTRE_SIGNOFF_2026-12-15.md)

Dùng sklearn Digits, ảnh 8×8 nội suy lên 12×12, đủ nhãn 0–9. Chia stratified theo seed `926031`, gồm **1.257 train / 180 validation / 360 test**, dùng lại split V0.2/V0.3. Mỗi góc dùng warm start V0.2, bốn lượt cân bằng hoạt động và 30 epoch replay STDP trên train. Mô hình dùng 16 burst mỗi frame và giữ ngưỡng L4 khi suy luận, WTA và hệ số replay của checkpoint hành vi. `VALID` là frame có ít nhất một xung OUT và bao gồm các frame hòa. `TIE` là frame có ít nhất hai OUT đồng hạng nhất với số xung dương. Hai tỷ lệ dùng mẫu số 360. Accuracy giữ quy tắc argmax của script, khi hòa chọn chỉ số nhỏ nhất. Cột đúng duy nhất ghi riêng dự đoán đúng với một OUT dẫn đầu.

| PVT | Validation Accuracy | Test Accuracy | Đúng / 360 | TIE | VALID | Đúng duy nhất / 360 |
|---|---:|---:|---:|---:|---:|---:|
| TT | 44,44% | **53,61%** | 193 | 29,17% | 100% | 161 |
| SS | 57,22% | **61,67%** | 222 | 20,28% | 100% | 194 |
| FF | 48,33% | **52,78%** | 190 | 29,44% | 100% | 155 |
| SF | 48,89% | **50,83%** | 183 | 30,83% | 100% | 146 |
| FS | 55,56% | **56,94%** | 205 | 23,06% | 100% | 192 |

Tại TT, số đúng theo chữ số 0–9 lần lượt là **31/36, 11/37, 24/35, 13/37, 22/36, 24/36, 23/36, 12/36, 11/35, 22/36**. V0.3 dùng giả định cũ báo cáo 74,44% accuracy và 8,61% TIE trên cùng split. Đợt này ghi kết quả hành vi với bộ tham số hiệu chuẩn theo Spectre. [Script hiệu chuẩn](../behavioral/ctw_snn_behavior_144.py) · [Số liệu V0.3](../behavioral/results/v03/metrics.json)

### Độ nhạy retention FF sau 20 µs

Baseline `Interactive.0` báo độ lớn drift FF **417,3 µV**. Mô hình giữ cùng trọng số đã học và kiểm tra riêng hai hướng dịch đồng đều trên các crosspoint có đấu nối.

| Dịch `VW` tại FF | Test Accuracy | TIE | VALID |
|---|---:|---:|---:|
| −417,3 µV | 53,33% | 31,39% | 100% |
| 0 µV | 52,78% | 29,44% | 100% |
| +417,3 µV | 48,89% | 33,06% | 100% |

### Chống bão hòa STDP · chạy lại 17/12/2026

Giữ nguyên baseline Spectre, transistor và cấu hình suy luận L4/WTA (`L4_VREF = 0,700 V`, shunt `0,60 V / 5 tick`). Sửa giá trị hiệu chuẩn hành vi `DV_LTD` góc SS từ `39,63` thành `40,77 mV` theo `Interactive.0`.

Replay đã áp dụng trace `exp(-|Δt|/τ)` với `τ = 2 µs` và cửa sổ 5 µs của mô hình. Lượt này dùng phương án giảm hệ số học, giữ nguyên trace. Với `ETA_OUT = 0,15 / 0,25 / 0,35`, bước danh định cho một cặp đơn vị tại giữa dải trọng số TT trước hệ số trace lần lượt là `11,73 / 19,55 / 27,36 mV` (LTP) và `10,85 / 18,08 / 25,31 mV` (LTD). Các mức này quét quanh thang bước hiệu dụng Stage C. Bước từng cặp và bước tổng hợp của minibatch còn phụ thuộc trace, cổng học và soft bound. `τ = 2 µs` là tham số behavioral hiện có. [Stage C mini](STAGE_C_MINI_4LAYER_NGSPICE_2026-12-16.md)

Mỗi góc dùng cùng checkpoint V0.2, thứ tự minibatch và split 1.257/180/360 theo seed `926031`. Chọn checkpoint trên 180 mẫu validation bằng `arg max (Acc_val, -TIE_val)` qua 30 epoch cho mỗi mức ETA. Nếu cả hai bằng nhau, giữ ứng viên gặp trước theo ETA tăng dần rồi epoch tăng dần. Giữ checkpoint đã chọn khi đánh giá 360 mẫu test. Baseline dùng `ETA_OUT = 0,8` và epoch 30. Bốn góc TT/FF/SF/FS lấy baseline từ lượt 16/12 ở bảng trên. SS chạy lại baseline với `DV_LTD = 40,77 mV` để so sánh cùng hiệu chuẩn, thay cho số SS lịch sử. Đã đối chiếu các chỉ số train/validation/test giữa hai lượt.

| PVT | ETA / epoch chọn | Val Accuracy sau | Test Accuracy trước → sau | Test TIE trước → sau | Test VALID trước → sau | Ảnh đúng duy nhất trước → sau (/360) | Trọng số L4 gần rail trước → sau (/160) |
|---|---:|---:|---:|---:|---:|---:|---:|
| TT | 0,25 / 7 | 59,44% | 53,61% → 56,67% | 29,17% → 22,50% | 100,00% → 100,00% | 161 → 179 | 137 → 57 |
| SS | 0,35 / 19 | 64,44% | 60,83% → 61,67% | 23,61% → 23,61% | 100,00% → 100,00% | 190 → 192 | 115 → 90 |
| FF | 0,25 / 4 | 59,44% | 52,78% → 58,33% | 29,44% → 20,56% | 100,00% → 100,00% | 155 → 190 | 138 → 51 |
| SF | 0,15 / 1 | 60,00% | 50,83% → 60,28% | 30,83% → 26,94% | 100,00% → 100,00% | 146 → 184 | 148 → 0 |
| FS | 0,25 / 6 | 68,33% | 56,94% → 65,00% | 23,06% → 20,00% | 100,00% → 100,00% | 192 → 209 | 117 → 45 |

Gần rail được đếm trên trọng số L3→L4 chuẩn hóa ở `w ≤ 0,05` hoặc `w ≥ 0,95`. Trọng số hai tầng trước khớp giữa hai lượt. Accuracy tăng tại cả năm góc, TIE giảm ở TT/FF/SF/FS và bằng baseline chạy lại tại SS. TIE sau tinh chỉnh còn 20,00–26,94%. [Log validation từng epoch](../behavioral/results/validation_anti_saturation_2026-12-17.csv)

Thử độ nhạy ngưỡng behavioral L4 ở ±20 mV trên validation tại checkpoint đã chọn, với dòng nền từng góc giữ theo bảng hiệu chuẩn. Các ô ghi Accuracy / TIE. FF có Accuracy validation cao hơn ở 0,720 V nhưng TIE cũng cao hơn. Tất cả lượt test dùng ngưỡng đã khóa 0,700 V.

| PVT | 0,680 V | 0,700 V | 0,720 V |
|---|---:|---:|---:|
| TT | 51,67% / 26,11% | 59,44% / 25,00% | 52,78% / 25,00% |
| SS | 56,67% / 17,22% | 64,44% / 14,44% | 60,56% / 21,67% |
| FF | 57,78% / 17,78% | 59,44% / 23,33% | 61,11% / 25,56% |
| SF | 59,44% / 26,67% | 60,00% / 26,11% | 53,89% / 30,00% |
| FS | 63,33% / 13,33% | 68,33% / 15,00% | 64,44% / 19,44% |

## 3. Lệnh chạy lại

```bash
for corner in TT SS FF SF FS; do
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python behavioral/ctw_snn_behavior_144.py \
    --corner "$corner" --anti-saturation --out "/tmp/ctw_behavior_$corner"
done
```

Bỏ `--anti-saturation` để chạy baseline với hiệu chuẩn SS đã sửa. Lượt tinh chỉnh lưu `validation_sweep.json` với log epoch, checkpoint được chọn và khảo sát ngưỡng.

Sau khi cấu hình bộ nạp model cục bộ, chạy phép đo FF như sau.

```bash
python stage_c_mini_4layer/verify_learn_repeater_ff.py \
  --step-ps 25 --out /tmp/ctw_repeater_ff.json
python stage_c_mini_4layer/verify_learn_repeater_ff.py \
  --step-ps 50 --wire-ff 15 --out /tmp/ctw_repeater_ff_wire15.json
```

Lượt đánh giá hành vi dùng Python 3.12, NumPy 2.5.5, SciPy 1.17.0, scikit-learn 1.8.0 và Numba 0.68.1. Lượt repeater dùng bộ nạp model cục bộ của repo và ngspice 44.2. Hai script chỉ cần bộ checkpoint và subcircuit đã có trong repo. Waveform, log mô phỏng và kết quả trung gian dùng để trích số liệu tại workspace riêng.
