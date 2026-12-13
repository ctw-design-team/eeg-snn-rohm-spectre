# Báo cáo Chặng 4A — Bước 1: Gương dòng PMOS Bias18 550 nA (3 corner)

**Ngày mô phỏng:** 13/12/2026 (GMT+7). **Phạm vi:** schematic/pre-layout trên ROHM 0,18 µm, Cadence Virtuoso / Spectre APS.  
**Trạng thái: PASS 3/3 bộ dữ liệu mirror tại Vout = 0,90 V và kiểm tra headroom; Iref = 550 nA lý tưởng cố định. Chưa xác nhận mạch reference tích hợp, startup hoặc post-layout.**

Báo cáo trích trực tiếp sáu VCSV xuất từ ViVA. Nhãn PVT theo cấu hình lab và tên file; trục quét xác nhận điện áp stop tương ứng, nhưng VCSV không tự chứng minh nhiệt độ, section model, revision hoặc dung sai của mỗi lần chạy. Cần lưu/đối chiếu netlist và raw log phù hợp trước sign-off.

## 1. Cấu hình DUT và testbench

- DUT: `tai_eeg_snn/bias18_v02/schematic`; testbench thực tế: `tb_bias18_v02`, instance `I0`.
- Hai `pmos18` giống nhau: `MP_REF550` và `MP_REP550`, W = 2,00 µm, L = 1,00 µm, m = 2 (theo schematic/OP đã quan sát). Source và bulk đều nối VDD. MP_REF550 diode-connected, drain = gate = PBIAS; MP_REP550 gate = PBIAS, drain = IOUT550.
- Nguồn dòng lý tưởng IREF rút **550 nA** từ PBIAS xuống GND, chỉ tồn tại trong testbench. VSUP đặt VDD; VTEST ép Vout của IOUT550. Quy ước Iout dương là dòng đi vào cực PLUS của VTEST. PBIAS là nút `/net3` trong các VCSV của testbench.
- DC sweep biến `vout` từ 0 đến VDD tương ứng, step 1 mV. Kiểm tra tại Vout = 0,90 V và tại Vout = PBIAS, với |VSG| = VDD − PBIAS. Chi tiết reference thực được ghi riêng trong [bản chốt ngày](daily_2026-12-13_wrapup.md).

| Corner | Section mục tiêu | VDD (V) | T mục tiêu (°C) | Điểm/file | VCSV | Điểm dữ liệu |
|---|---|---:|---:|---:|---:|---:|
| TT | NT/PT | 1.80 | 27 | 1801 | 2 | 3602 |
| SS | NS/PS | 1.62 | −40 | 1621 | 2 | 3242 |
| FF | NF/PF | 1.98 | 125 | 1981 | 2 | 3962 |
| **Tổng** | | | | | **6/6** | **10.806** |

Cả sáu file có dữ liệu hữu hạn, đúng trục quét; hai trục của mỗi corner khớp nhau. Đây là kiểm tra dữ liệu và chức năng mirror, không phải kết quả đo silicon.

## 2. Bảng kết quả chính

| Corner | PBIAS (V) | abs(VSG) (V) | Iout khi Vout = PBIAS (nA) | Iout tại 0,90 V (nA) | Sai số tại 0,90 V | Rout, 0,2–0,9 V (MΩ) | Vout_max grid (V) | Headroom grid (mV) | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| TT | 1.3489 | 0.4511 | 550.00 | 566.69 | +3.03% | 29.35 | 1.634 | 166 | PASS |
| SS | 1.0462 | 0.5738 | 550.00 | 556.61 | +1.20% | 23.29 | 1.429 | 191 | PASS |
| FF | 1.6753 | 0.3047 | 550.00 | 575.00 | +4.55% | 38.77 | 1.825 | 155 | PASS |

**Ghi chú cột |VSG|:** trị tuyệt đối điện áp source–gate. PBIAS lấy median của trace DC cùng corner. Tại Vout = PBIAS, dòng ngõ ra được nội suy tuyến tính ở giao điểm, không nhất thiết có mẫu đúng tại điện áp này.

| Corner | PBIAS median (V) | ΔPBIAS peak-to-peak trên toàn sweep (µV) | Iout @ 0,2 V (nA) | Iout @ 0,9 V (nA) | Iout @ Vout = PBIAS, nội suy (nA) |
|---|---:|---:|---:|---:|---:|
| TT | 1.348905869 | 0.017134 | 590.534945 | 566.688635 | 549.999997 |
| SS | 1.046191210 | 0.025636 | 586.664229 | 556.610730 | 549.999998 |
| FF | 1.675301831 | 0.032253 | 593.057968 | 575.001714 | 549.999947 |

Cả ba PBIAS biến thiên xấp xỉ ≤ 0,03 µV khi hiển thị đến 0,01 µV. **Giá trị cực đại chưa làm tròn là 0,032253 µV ở FF** (nhỏ hơn 0,033 µV), không diễn giải giới hạn 0,030000 µV là một phép PASS tuyệt đối. Đây là độ trôi theo Vout trong từng corner với Iref lý tưởng, không phải độ ổn định điện áp PBIAS từ SS sang FF.

Phương pháp:
- Sai số (%) = 100 × (Iout / 550 nA − 1). Dải đánh giá pre-layout đang sử dụng là 522,5–577,5 nA (±5%).
- Rout secant = (0,90 − 0,20) / (Iout(0,20) − Iout(0,90)), tính bằng Ω, đổi sang MΩ. Không đánh đồng Rout secant với 1/gds OP tại một điểm.
- Vout_max grid = điểm quét cuối cùng có Iout ≥ 522,5 nA. Headroom = VDD − Vout_max. Nội suy tuyến tính qua giao điểm cho giá trị tham khảo chính xác hơn; bảng chính dùng điểm grid bảo thủ.

## 3. Compliance: phân biệt giới hạn dưới dòng và cả dải ±5%

| Corner | Khoảng Vout trên grid đạt cả hai biên ±5% (V) | Khoảng giao điểm nội suy (V) | Vout_max nội suy (V) | Headroom nội suy (mV) |
|---|---|---|---:|---:|
| TT | 0.585–1.634 | 0.584847–1.634847 | 1.634847 | 165.153 |
| SS | 0.416–1.429 | 0.415840–1.429718 | 1.429718 | 190.282 |
| FF | 0.805–1.825 | 0.804146–1.825165 | 1.825165 | 154.835 |

Miền chung trên grid của ba corner: **0,805–1,429 V**; 0,90 V thuộc miền này. Headroom xấu nhất theo grid là **191 mV ở SS**. Tuy nhiên, ở Vout gần GND, CLM làm Iout lớn hơn biên +5%; không tuyên bố cả miền 0 → Vout_max đều đạt ±5%. Tại Vout = 0 V, Iout lần lượt khoảng 597,285 / 595,131 / 598,187 nA (TT/SS/FF). FF tại 0,90 V chỉ còn khoảng 2,498 nA biên đến 577,5 nA. Cần đo lại với tải thực và reference tích hợp.

Ảnh OP TT tại Vout = 0,90 V trước đó cho thấy MP_REF550 và MP_REP550 ở region = 2; |ID| tương ứng khoảng 549,998 và 566,685 nA, |VSG| ≈ 0,451094 V, |VDSAT| ≈ 80,219 mV. gm khoảng 11,849/12,200 µS, ro OP khoảng 22,98/28,80 MΩ (reference/replica). Đây là số đọc ảnh OP tại TT, không phải bộ OP đầy đủ ba corner.

## 4. Nguồn dữ liệu và truy vết

Tên file xuất của người thực hiện và SHA-256 (dữ liệu mô phỏng do nhóm tạo, không phải model PDK):

| VCSV nguồn | Điểm | SHA-256 |
|---|---:|---|
| Bias18_TT_IOUT550.vcsv | 1801 | 791f0886a7b45184a2c15272c04714db55ea063c15a514ab1b7f7a411b00604d |
| Bias18_TT_PBIAS.vcsv | 1801 | 4442d43d5510da5f1e2312da51db499fc9ee45c1113740663647dedc896400b4 |
| Bias18_SS_IOUT550.vcsv | 1621 | a07e4233644df479d8db51fb67dbf3b060359a7b7bda0171328968b53e1b7de5 |
| Bias18_SS_PBIAS.vcsv | 1621 | 52d9c631bfc2e8f5c590baa073abf9560a9bfedfaf33edf2587909bbdb7a99c6 |
| Bias18_FF_IOUT550.vcsv | 1981 | f6d76158fd4991043a0857cb0bd9ed61dca55f5ffdd485d191b0c77be10c3aa7 |
| Bias18_FF_PBIAS.vcsv | 1981 | 4e58b83691dc554b9a7ab9651dafbe9a2eda551412b2f76b4fe47c750428f3b4 |

## 5. Release gate và phạm vi NDA

- **PASS 3/3** chức năng gương dòng 1:1 có Iref cố định 550 nA, theo VCSV tại Vout = 0,90 V và headroom nêu trên.
- Pending: đối chiếu full raw log và section thực của từng run; độ chính xác PVT của self-bias thực, tự khởi động, compliance/load và các đầu ra VLEAK/VW_MIN/VW_MAX. Chưa đánh PASS cho bias18_v02 hoàn chỉnh.
- Baseline và các ràng buộc: [kiểm toán sáu nguồn bản sạch](ROHM180_Audit_6_Sources_Stage3_4_2026-12-13.md). Không lưu bản model, deck, netlist/log gốc, tài liệu foundry, ảnh thông tin lab hoặc file VCSV thô trong commit này. Chỉ số liệu trích xuất và mô tả schematic do nhóm thiết kế.
