# Chốt phiên lab — 13/12/2026 (GMT+7) | ROHM180 SNN

**Dự án:** SNN 4 lớp 144 → 32 → 16 → 10, core 1,8 V; thiết kế tại library `tai_eeg_snn`, Cadence Virtuoso/Spectre APS. Phạm vi ngày hôm nay: các dữ liệu mô phỏng schematic và kiểm toán tĩnh. Không có tuyên bố tape-out/đo silicon/physical sign-off. Báo cáo ngày này cập nhật trạng thái analog mới hơn [PROGRESS.md ngày 12/12](../PROGRESS.md); các ước lượng cũ, đặc biệt giới hạn CTM 15%, không được dùng như kết quả đã đo hoặc quy tắc release hiện hành.

## 1. Dashboard cuối ngày

| Hạng mục | Trạng thái thực tế | Bằng chứng / điều kiện còn lại |
|---|---|---|
| Chặng 1 — MOSFET ROHM180 | **PASS 84/84 VCSV độc lập, 18/18 nhóm** | 151.284 điểm; đầy đủ TT/SS/FF theo tên file và L = 0,18/1,00 µm. Chờ đối chiếu toàn bộ raw Spectre log (VDD/temp/model/solver) — không đồng nghĩa sign-off |
| Chặng 2 — MIM AC pre-layout | **PASS 6/6 điểm** | TT 27 °C, Vac = 1 V, 100 kHz/1 MHz, C0=25 fF, C1=100 fF, C2=300 fF; C_par,BOT = Pending PEX |
| Kiểm toán sáu nguồn | **Hoàn tất kiểm toán tĩnh** | Baseline nominal, các vấn đề tech/deck/PDK và checklist được giữ trong bản sạch; chưa chạy sign-off trong phiên audit |
| Chặng 3 — Layout/DRC/LVS/PEX | **Do thành viên khác phụ trách** | Chưa có bằng chứng DRC/LVS/PEX mới được cung cấp; PEX kit còn phải xác nhận |
| Chặng 4A.1 — mirror PMOS 550 nA | **PASS 3/3 corner với Iref lý tưởng** | 6/6 VCSV, 10.806 điểm, headroom tại biên −5% = 155–191 mV theo grid; xem báo cáo riêng |
| Chặng 4A — beta-multiplier thực | **Đã dựng và mô phỏng DC continuation** | RSET cố định 68 kΩ: 3/3 giữ nghiệm dòng khác 0 khi kick_off=1; 1/3 đạt ±5% tuyệt đối tại Vout=0,90 V |
| Chặng 4A — dò RSET | **3/3 giá trị dòng đạt theo dữ liệu với R khác nhau** | Chưa đủ log/netlist xác nhận từng R và section (đặc biệt SS mới nhất); không coi là PASS cùng phần cứng/cùng cấu hình |
| Chặng 4A — trim/startup/nhánh phụ | **Pending** | `bias18_ref_trim` là phương án đề xuất; chưa nhận schematic/waveform xác nhận. IREF_EXT/startup, VLEAK, VW_MIN, VW_MAX vẫn cần hoàn thiện |
| Chặng 4B — LIF18 V0.2 (L1–L5) | **Chưa chạy** | Comparator ICMR ở SS, rồi tích hợp và 3-corner test functional |

### Báo cáo liên quan

- [Chặng 1 — stage1_mosfet_3corner_summary.md](stage1_mosfet_3corner_summary.md)
- [Chặng 2 — stage2_mim_ac_prelayout.md](stage2_mim_ac_prelayout.md)
- [Chặng 4A.1 — stage4a_bias18_550n_mirror_3corner.md](stage4a_bias18_550n_mirror_3corner.md)
- [Kiểm toán sáu nguồn — bản sạch NDA](ROHM180_Audit_6_Sources_Stage3_4_2026-12-13.md)

## 2. Kết quả đã đóng theo phạm vi và baseline kỹ thuật

### 2.1 MOSFET và AC MIM

- Chặng 1 đã kiểm tra 85 VCSV nhận được, loại một bản ID logarithmic trùng dữ liệu; còn 84 file độc lập (3 × 28), 18 nhóm. Sáu thông số OP id, vth, gm, gds, vdsat, region, cùng sweep ID–VDS ở 10/200 nA tại L=1,00 µm. Số liệu báo cáo cho thấy PMOS L=1,00 µm có compliance ±5% tốt (khoảng 162–214 mV tại các điểm đã đo); NMOS L=1,00 µm cần headroom lớn hơn (535–738 mV). Sử dụng đúng số liệu đặc tuyến, còn đối chiếu raw log từng group. Netlist FF L100 ID–VDS đã quan sát khai báo NF/PF, VDD=1,98 V, temp=125 °C và reltol=1e-3; TT/SS người thực hiện xác nhận cùng quy trình. Không tự gắn errpreset=conservative khi chưa có chứng cứ option tương ứng (đặc biệt với DC).
- Chặng 2 đã xác nhận `C = abs(Im(I))/(2πf × Vac)` cho hai tần số, Re(I)=0 và đúng 1,00 fF/µm²: C0 5×5 µm = 25 fF; C1 10×10 µm = 100 fF; C2 **15×20 µm = 300 fF**, area 300 µm². Netlist schematic dùng capacitor hai cực lý tưởng; TT NT/PT, 27 °C, Vac=1 V, 0 errors, 1 warning SPECTRE-17101, 3,86 s. **C_par,BOT = Pending PEX**, không gán 0 hay suy từ C_nom. Không suy ra MIM process/mismatch corner từ NT/PT.

### 2.2 Mô hình, thiết bị và các vấn đề layout bàn giao

| Corner kết hợp | Section NMOS/PMOS mục tiêu | VDD | Temp |
|---|---|---:|---:|
| TT | NT/PT | 1.80 V | 27 °C |
| SS | NS/PS | 1.62 V | −40 °C |
| FF | NF/PF | 1.98 V | 125 °C |

- Baseline `bu40n1.mdl` gốc + `bu40n1.skw` đúng cặp section, không dùng biến thể `bu40n1_hung.mdl`. Các bản model rời do user cung cấp khớp SHA-256 của nominal/skew trong archive; việc đó không tự xác nhận hash của model được nạp trên mọi run lab. Bổ sung SF/FS, VDD/T độc lập về sau.
- Chỉ dùng `nmos18`, `pmos18`, `mimcap`, `lpph` khi cần. CDF MOS W=0,22–50 µm, L=0,18–5 µm, grid 0,02 µm; bulk P→VDD, N→GND; chân nguồn/đất VDD/GND. Chọn W≥3 µm cho lpph; kiểm Actual Resistance. CDF resistor nominal chưa có model variation/TC được xác nhận.
- Ngân sách bảo thủ **CTM ≤10%** diện tích CHIP thật (không dùng 15% trong dự toán cũ khi deck chưa được xác nhận revision); tụ lớn hơn 100 fF ưu tiên chia mảng 10×10 hoặc 5×5 µm để dễ kiểm via/DRC. Cần tính cả dummy/fill và area union thực, không coi việc chia mảng tự động đạt DRC.
- Ba phát hiện quan trọng từ audit: **ATTACH 35 m5t** bất nhất layer label M5 của LVS (nguy cơ nhận pin sai); **DR71363** kiểm mật độ VIA4 trên CTM khiến mẫu lớn C2 có nguy cơ thiếu via (suy ra tĩnh, chưa chạy DRC); **nmos33/pmos33 Diff2=nil** trong PCell active có thể làm thiếu marker thick-oxide, cùng khác biệt model/CDF. HOLD MOS 3,3 V; không tự sửa deck.
- Chặng 3 chuyển nhóm layout: kiểm physical well/substrate pickup, marker và MIM, DRC/LVS trước rồi xin PEX/antenna kit được phép. Chưa có sign-off/kit PEX hoàn chỉnh trong sáu nguồn.

### 2.3 Gương dòng PMOS — Chặng 4A.1 đã đạt

`bias18_v02`, `tb_bias18_v02`: 2 PMOS diode/replica W=2 µm L=1 µm m=2; Iref=550 nA lý tưởng trong testbench. Tại Vout=0,90 V, Iout TT/SS/FF = 566,689 / 556,611 / 575,002 nA, sai số +3,034/+1,202/+4,546%, cùng trong ±5%; Vout_max theo grid 1,634/1,429/1,825 V, headroom 166/191/155 mV. Đây là mirror benchmark, không phải kết quả bias tự cấp dòng. **PASS 3/3** với thiết lập đã mô tả; xem bảng đầy đủ và SHA-256 sáu file trong báo cáo riêng.

## 3. Kết quả reference thực đã chạy (không bỏ sót phiên cuối ngày)

### 3.1 Schematic beta-multiplier: `bias18_ref_core`

Cell này tách khỏi benchmark mirror; testbench `tb_bias18_ref_core`, instance I0. Topology đã dựng thực tế theo ảnh schematic:

| Linh kiện | Cell / sizing W/L/m | Kết nối chính |
|---|---|---|
| MP_REF550 | pmos18, 2/1 µm, m=2 | D=G=PBIAS; S=B=VDD |
| MP_LOOP550 | pmos18, 2/1 µm, m=2 | D=VBN_REF; G=PBIAS; S=B=VDD |
| MP_REP550 | pmos18, 2/1 µm, m=2 | D=IOUT550; G=PBIAS; S=B=VDD |
| MN_DIO | nmos18, 1/1 µm, m=2 | D=G=VBN_REF; S=B=GND |
| MN_R | nmos18, 1/1 µm, m=4 | D=PBIAS; G=VBN_REF; S=VR; B=GND |
| RSET | lpph W=3 µm, Rinput=68.000 Ω, Actual=67.999,93 Ω | VR → GND |

Các pin debug: VDD, GND, PBIAS, IOUT550, VBN_REF, VR. Các kích thước là schematic đã dựng; kiểm lại effective CDF khi tái lập.

**Test DC:** VSUP `vdd` theo PVT; VTEST `vout=900m`; nguồn kích lý tưởng external sink tại PBIAS là `iref=200n*(1-kick_off)`; quét `kick_off` từ 0 đến 1, step 0,02. Ở điểm cuối, IREF kích = 0 A. Đây là DC continuation từ nghiệm có kích, chỉ chứng minh tồn tại nghiệm khác 0 khi bỏ kích; chưa chứng minh ổn định động hay tự khởi động từ rail bằng 0. Output /VTEST/PLUS là Iout; tiếp tục lấy PBIAS, VBN_REF, VR. Không dùng dcOpInfo lúc kick_off=0 để thay thế điểm cuối sweep.

### 3.2 RSET cố định 68 kΩ — 12/12 VCSV; 612/612 mẫu hữu hạn

| Corner | Iout @ kick_off=0 (nA) | Iout @ kick_off=1 (nA) | Sai số ở điểm cuối | PBIAS (V) | VBN_REF (mV) | VR (mV) | VR/RSET (nA) | Dòng ±5% |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| TT | 942.608 | 573.403 | +4.255% | 1.348358 | 445.357 | 37.844578 | 556.538 | PASS |
| SS | 807.002 | 456.289 | −17.038% | 1.054096 | 553.887 | 30.635619 | 450.524 | FAIL |
| FF | 1084.311 | 694.342 | +26.244% | 1.664520 | 322.955 | 45.209021 | 664.839 | FAIL |

VR/RSET dùng R danh định actual từ CDF; không coi là một phép đo ID độc lập hoặc mô hình TCR của điện trở thật. Iout có thêm sai lệch mirror do VSD các nhánh khác nhau. Không nói reference tự ổn định theo PVT: hiệu chỉnh TT thuần túy không loại được lệch ngược dấu ở SS và FF. Cả ba góc giữ nghiệm khác 0 khi loại dòng kích, nhưng sai số IOUT chỉ PASS 1/3 theo ngưỡng ±5% đang dùng. Chưa sweep compliance với self-bias thực.

Nguồn: `Ref550_TT_{IOUT,PBIAS,VBN,VR}.vcsv`, `Ref550_SS_IOUT(1).vcsv` cùng ba trace SS PBIAS/VBN/VR, và bốn trace `Ref550_FF_{IOUT,PBIAS,VBN,VR}(1).vcsv`. 51 điểm/file. Nhãn corner dựa tên file/quy trình. Log TT lần đầu: 27 °C, V(net5)=1,8 V, Spectre APS, 0 errors, 5 warnings, 4 notices, reltol=1e-3, vabstol=1 µV, iabstol=1 pA, gmin=1 pS. Raw netlist đầy đủ của cả ba run cần đối chiếu.

### 3.3 Dò RSET — kết quả cuối cùng của ngày

RSET khởi đầu cho phép thử từng góc được ước lượng từ R_old × Iout_old/550 nA. Người thực hiện được hướng dẫn đổi riêng Rinput theo góc (giữ MOS và W_R=3 µm). Các VCSV cuối có 51/51 mẫu hữu hạn mỗi file, trục kick_off 0→1. Điểm cuối:

| Corner | RInput thử nghiệm được hướng dẫn (kΩ) | Iout @ kick_off=1 (nA) | Sai số | Tình trạng bằng chứng |
|---|---:|---:|---:|---|
| TT | 70.9 | 549.098109 | −0.163980% | PASS giá trị dòng; log tương ứng 1,80 V/27 °C, 0 errors |
| SS | 56.4 | 548.857553 | −0.207718% | PASS giá trị dòng; VCSV mới, chưa có raw log cuối xác nhận 1,62 V/−40 °C |
| FF | 85.8 | 541.917831 | −1.469485% | PASS giá trị dòng; log 1,98 V/125 °C, 0 errors |

Các file xuất vẫn dùng chuỗi tên R85800 ngay cả khi được hướng dẫn đổi R; log Spectre không in RSET hoặc section. Vì vậy **giá trị RInput được ghi là thiết lập dự kiến, chưa xác nhận độc lập actual R/section từ generated netlist**. Không ghi 3/3 PASS PVT cùng RSET/cùng code. Tất cả chỉ kiểm tại Vout=0,90 V và kick_off=1.

| VCSV point cuối được chọn | SHA-256 |
|---|---|
| Ref550_TT_R85800_IOUT(2).vcsv | 7ce48b4d14705e60ca18f601dbd5fabbd3446e975d8bc286e6ca9fbf5ac8661b |
| Ref550_SS_R85800_IOUT(2).vcsv | 6f5baee9db74617cc34979b77cdc941e39b2bb3f9900f1594cb5fde253c71300 |
| Ref550_FF_R85800_IOUT(1).vcsv | 3399f5c05b8717575675badb30689f1df071cbdd8dbe91980956ca997e1ebd72 |

**Nhật ký sai cấu hình đã xử lý, không dùng để kết luận corner:**

| Lần thử | Nhãn góc | VDD/temp thấy trong log | Iout cuối (nA) | Đánh giá |
|---|---|---|---:|---|
| R85800 đợt đầu | TT | 1,98 V / 27 °C | 477.431 | Sai rail |
| R85800 đợt đầu | SS | 1,98 V / −45 °C | 419.811 | Sai rail & nhiệt độ |
| R85800 đợt đầu | FF | 1,98 V / 125 °C | 541.918 | Dữ liệu dòng được giữ; R/section còn pending |
| R85800 đợt sau | TT | 1,80 V / 27 °C | 450.317 | Rail/temp đúng, R/section phải xác nhận; không đạt dòng |
| R85800 đợt sau | SS | 1,62 V / −40 °C | 362.557 | Rail/temp đúng, R/section phải xác nhận; không đạt dòng |
| Sau chỉnh R dự kiến | SS | 1,80 V / −40 °C | 595.121 | Sai rail — loại khỏi kết luận SS |
| Sau sửa rail SS | SS | Chưa nhận log cuối | 548.858 | Chọn VCSV mới nhất cho mục 3.3; chờ xác nhận cấu hình |

Bản FF R85800 gửi lại có dữ liệu số giống bản trước, không đếm thành một run độc lập. Các log đã xem kết thúc 0 errors, 5 warnings và 4 notices (SPECTRE-17101 do checklimitdest=psf và CMI-2426 liên quan Cdsc/Cdscd của MN_DIO, lặp từ model check); cần review nguyên nhân/cảnh báo với lab, không tự sửa card. 0 errors là completion, không thay cho kiểm cấu hình/độ chính xác/startup.

## 4. Điểm dừng và handoff buổi lab kế tiếp

**Bắt đầu từ `bias18_ref_core` đã có; giữ bản baseline. Không làm lại các bài mirror/MIM đã đạt.** Nếu thiếu bằng chứng, lấy netlist/log đã lưu trước, không chạy lại vô ích.

### 4.1 Hoàn thiện Bias18 550 nA

1. Xác minh netlist generated của các phép thử RSET cuối: giá trị actual R, VDD/temp, pair NT/PT, NS/PS, NF/PF và IREF. Lưu ID/hash kết quả đúng tại lab; không đưa model/netlist/log nguyên bản có thông tin nhạy cảm lên repo.
2. Phương án trim 3 mức đang đề xuất, **chưa xác nhận đã dựng**: copy `bias18_ref_core` thành `bias18_ref_trim`. Thay RSET bởi R0=56,4 kΩ, R1=14,5 kΩ, R2=14,9 kΩ mắc nối tiếp từ VR đến GND (lpph, W=3 µm, kiểm actual). RTAP1 nằm giữa R0/R1; RTAP2 giữa R1/R2. Hai nmos18 MN_TRIM1/2 W=4 µm L=0,40 µm m=1: drain lần lượt RTAP1/RTAP2, source và bulk GND, gate TRIM1/TRIM2. Hai pin input chỉ là phương án test/trim, chưa khóa pinout cuối.
   
   | Corner | TRIM1 | TRIM2 | R_eff lý tưởng |
   |---|---|---|---:|
   | SS | VDD | 0 | 56,4 kΩ |
   | TT | 0 | VDD | 70,9 kΩ |
   | FF | 0 | 0 | 85,8 kΩ |

   R_on và leakage làm R_eff lệch giá trị lý tưởng. Chạy DC continuation cùng cấu hình, đo IOUT/PBIAS/VBN/VR và current qua trim switch, sau đó sweep compliance Vout tại ba corner. Đây là trim theo điều kiện, không phải bù PVT tự động; nếu specification yêu cầu một code cố định hoặc không có chân trim, cần giải pháp bù nhiệt/process và kiểm SF/FS, VDD/T độc lập. Không tô xanh toàn bộ bias chỉ vì ba mã khác nhau đạt dòng.
3. Hoàn thiện `bias18_v02`/testbench `tb_bias18_550n` theo interface phê duyệt: IREF_EXT (nếu dùng cho bring-up/trim) và startup on-chip phải rõ ràng. IREF lý tưởng trong testbench không được coi là startup on-chip. Kiểm ramp VDD chậm/nhanh, từ 0 V, các initial state/power-cycle, tải đúng, không mắc nghiệm zero-current; IOUT, PBIAS, VBN_REF, startup-current tắt sau ổn định, thời gian settle/overshoot, dòng nguồn và headroom. Sau đó kết nối các bias branch PBIAS/VLEAK/VW_MIN/VW_MAX, kiểm dcOp/compliance/load TT/SS/FF. Các tỷ lệ current-divider/pre-design trong workbook (nhánh 275 nA, N mirror 11:1 xuống 25 nA, P mirror 5:4:1 tạo 20 và 5 nA) chỉ là điểm khởi đầu, chưa mô phỏng; NMOS cần review L/compliance và current leakage.
4. Chốt tolerance dòng tuyệt đối, compliance và interface theo tải LIF thật; ±5% đang là engineering gate dùng cho so sánh, không phải thông số foundry hoặc cam kết silicon. RSET CDF ideal chưa có biến thiên điện trở/TC/mismatch được xác nhận; không suy drift nhiệt silicon từ run này.

### 4.2 Phần 4B — `lif18_v02`, `tb_lif18_5func`

Trước tiên dựng comparator standalone, kiểm ICMR quanh **VREF=0,65 V ở SS 1,62 V, −40 °C, NS/PS**, kiểm Vtrip, offset/delay, output swing, tải và bias source thực. Chưa khẳng định ICMR pre-design 0,20–0,87 V là kết quả đo. Khi đạt, ghép tích phân/leak/pulse-limiter/reset và đo đầy đủ:

| Test | Chức năng | Bằng chứng cần |
|---|---|---|
| L1 | Integration | Iinj, Vmem(t), slope/charge, không spike trước ngưỡng |
| L2 | Leak | Vmem decay khi ngừng kích, Ileak, thời gian trở về vùng nghỉ |
| L3 | Threshold & Spike | Vtrip/ICMR, VSPIKE width/levels/count/delay, tải thực, không false/double spike |
| L4 | Self-Reset | Reset time, Vmem sau reset, re-arm/refractory, không latch |
| L5 | External Reset | Ưu tiên reset đúng, thử khi tích điện/sát ngưỡng/đang spike, phục hồi sau nhả |

Chạy **5 chức năng × 3 combined corners = tối thiểu 15 trường hợp chức năng** theo stimulus/spec đã chốt; kiểm thêm các tải/ramp/corners độc lập cần thiết. Lưu waveforms, metric, error/warning, rail, model section, actual C/W/L/m. Chưa có PASS thực nghiệm ROHM L1–L5. Không mang kết quả GF180 hoặc pre-design 3,67 µs/10 µs/94,55 ns sang làm bằng chứng ROHM. Chặng 3 do layout team làm song song; post-layout LIF chỉ thực hiện khi có PEX phù hợp.

## 5. Quy tắc NDA và trạng thái phiên làm việc

Commit hôm nay chỉ gồm ba báo cáo Markdown sạch, số liệu mô phỏng trích xuất và kết luận kỹ thuật dẫn xuất. Tất cả raw VCSV, netlist, log có thông tin lab, tài liệu kiểm toán đầy đủ và PDK/model/rule/tech/GDS gốc được giữ ở nơi được cấp phép; không sao chép card/deck/PCell hay nội dung tài liệu thiết kế foundry. Không sửa PDK hoặc rule để ép PASS. Chốt phiên 13/12/2026 tại bước **đánh giá/dựng RSET trim trước startup**, chưa ký PASS bias hoàn chỉnh hay layout.
