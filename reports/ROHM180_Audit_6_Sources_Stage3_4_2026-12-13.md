# KIỂM TOÁN KỸ THUẬT SÁU NGUỒN — ROHM 180 nm / BU40N1 | Bản sạch NDA

**Ngày kiểm toán:** 13/12/2026 (GMT+7). **Dự án:** SNN 4 lớp 144 → 32 → 16 → 10.  
**Mục đích:** giữ các kết luận, quyết định thiết kế, phạm vi bằng chứng, rủi ro và gate thực thi cho Chặng 3–4. Được biên soạn lại từ audit kỹ thuật nội bộ `ROHM180_Audit_6_Sources_Stage3_4_2026-12-13.md` (SHA-256 bản đầy đủ tại project: 90102a204268779bd638eb66de8709c92c75a88c3814177a03c32e93a5fb3cdd). Đây là **bản tổng hợp rút gọn đã làm sạch**, không thay tài liệu PDK được cấp phép. Bản đầy đủ và sáu nguồn gốc vẫn giữ tại kho được phép; không đưa nội dung model card, đoạn code PCell, rule deck, layer map/techfile gốc, GDS, ảnh hay thông tin truy cập máy lab vào báo cáo repo.

Kiểm toán ban đầu là read-only/tĩnh, không tự thay PDK, không chạy Virtuoso/Spectre/Calibre trong phiên audit. Các trạng thái mô phỏng mới cuối ngày được cập nhật trong [daily wrap-up](daily_2026-12-13_wrapup.md). Phân biệt dữ kiện từ tài liệu, suy ra từ hình học/câu lệnh (cần run kiểm chứng), kết quả mô phỏng thực, target Tracker và mục đang thiếu.

## 1. Sáu nguồn và phạm vi

| ID | Nguồn | Nội dung đã được đối chiếu tại phiên audit |
|---|---|---|
| S1 | Archive vdecRO180PDK | Kiểm ZIP CRC, cấu trúc 15 cell, schematic/symbol/layout/netlisting views, CDF/callback và PCell; đối chiếu giới hạn thiết bị và hình học |
| S2 | Archive rohm018_cadence | Kiểm ZIP CRC, nominal/variant model và skew, Calibre DRC/LVS/density, tech/stream map, frame/pad data. Không tìm thấy kit extraction RC hoàn chỉnh |
| S3 | Rule.pdf (BU40N1 Rev. 2.00) | Đọc/OCR 79 trang, xem lại ảnh các bảng và hình quyết định; đối chiếu rule với executable deck, không coi hai revision chắc chắn đồng nhất |
| S4 | Thư mục SNN_4Layer_144-32-16-10_ROHM180_Cadence | Duyệt 5 thư mục con và tài liệu model; tài liệu model sau chuẩn hóa whitespace tương ứng nominal + skew của S2, không phải biến thể _hung. Snapshot Drive lúc đọc chưa có đầy đủ raw MOS/MIM/layout |
| S5 | SNN_4Layer_144-32-16-10_ROHM180_Tracker | Đọc 4 tab; chốt kiến trúc, mục tiêu/tiến độ và PVT; không coi deadline hoặc đánh dấu Tracker thay cho log thật |
| S6 | Last_login.docx | Đọc 4 trang/9 ảnh nhúng: nhận diện môi trường CAD, lựa chọn model, flow ADE/Calibre/RVE, ví dụ lỗi pickup. Không tái công bố ảnh, host, account, đường dẫn, license |

Phân tích tĩnh CDF/PCell không đồng nghĩa đã mở OA để kiểm effective CDF hoặc generated submaster của mọi kích thước. Đọc geometry frame không là DRC sign-off. Không khẳng định artifact thiếu trong sáu nguồn không tồn tại ở kho khác.

## 2. Quyết định GO/HOLD và baseline

**GO:** tiếp tục schematic/pre-layout core 1,8 V, thiết kế bias/LIF và smoke NMOS–MIM DRC/LVS tại nhóm layout.

**HOLD:** PEX/C_par,BOT thực khi chưa có kit, release layout/tape-out, MOS HV 3,3 V/IO, full-chip density/antenna/IR/EM, standard-cell mapping/STA và MC foundry chưa có chứng cứ.

Model baseline: `bu40n1.mdl` gốc + đúng các section trong `bu40n1.skw`. Phiên audit và tài liệu lab/Drive nhất quán về nominal. Không dùng `bu40n1_hung.mdl` như bản thay thế mặc định: có khác biệt model/bin và provenance chưa phê duyệt. Không chép thông số card. Fingerprint kiểm revision (không tái tạo nội dung):

| Thành phần | SHA-256 bản nominal/variant đã audit trong nguồn được phép |
|---|---|
| bu40n1.mdl | ea93afcb735078214cf76301f00477f82431a8d81a11f1b127f1336b21d122e9 |
| bu40n1.skw | 4bc9fa4c006d7f6287cde2f4329f500c467b8bf31f6af46c4e11900f01db0b7a |
| bu40n1_hung.mdl (không dùng) | d061fd077325e036500f6112560f428e4f99803dff312f6beef556c041e3e3fc |

Hash đối chiếu file model được cấp phép, không phải chứng chỉ foundry valid/sign-off. Bản nominal/skew rời được cung cấp ngày 13/12 cũng khớp byte với archive đã audit; effective model path/section tại từng run lab vẫn phải đối chiếu.

| Corner kết hợp | NMOS / PMOS | VDD | Temp |
|---|---|---:|---:|
| TT | NT / PT | 1,80 V | 27 °C |
| SS | NS / PS | 1,62 V | −40 °C |
| FF | NF / PF | 1,98 V | 125 °C |

Bổ sung SF/FS, quét điện áp và nhiệt độ độc lập sau baseline. Các section là MOS corner; không tự gán passive corners thống kê, resistor TC/cap mismatch/MC khi chưa có model và đơn vị được xác nhận.

## 3. Quy tắc thiết kế đã khóa cho nhóm schematic/layout

| Hạng mục | Quyết định và lý do |
|---|---|
| Core MOS | Dùng nmos18/pmos18; chọn W từ 0,22–50 µm, L từ 0,18–5 µm, grid 0,02 µm; kiểm effective CDF/model bin trên cả W/L và m |
| Body/pins | Tên VDD/GND chuẩn, PMOS well về VDD, NMOS substrate về GND. Layout phải có physical tap thật; pin label và schematic connection không đủ chứng minh pickup |
| MIM | mimcap nominal 1,00 fF/µm². Tính cInput từ W×L, kiểm Actual C, grid và geometry. Dải nominal dùng 4–30 µm mỗi chiều, 16–900 fF trên mỗi hình; callback L không tự đảm bảo Lmax vật lý. Không vượt giới hạn, tụ >100 fF chia cell 5×5 hoặc 10×10 khi phù hợp; kiểm diện tích/via từng segment |
| LPPH | W≥3 µm theo lựa chọn bảo thủ dự án; CDF range Rinput 1.050–105.000 Ω, length dẫn xuất, bước geometry 0,04 µm; đọc Actual R. R lớn hơn giới hạn thì chia series. Nominal resistor model không thay cho biến thiên thực; không tự dùng TC chưa rõ đơn vị |
| CTM | Ngân sách **≤10% diện tích CHIP thực tế** cho CTM union gồm dummy/fill liên quan; tài liệu và executable density deck bất nhất. Kết luận cũ ≤15% không dùng làm giới hạn release |
| MIM routing | Giữ vùng CTM không có routing/poly/device trái rule; kiểm marker và via density. Bottom plate CBM phải xử lý lối ra theo stack được cho phép (không đặt VIA3 trực tiếp trên CBM hoặc hình M4 nối liền); cần layout smoke và deck thật |
| HV / IO | HOLD nmos33/pmos33/IO 3,3 V đến khi kiểm marker, model, rule, level shifter, kit IO và library số. Không cấp 3,3 V vào core 1,8 V |

Những số liệu trên là ràng buộc bảo thủ/giá trị đầu vào thiết kế đã chốt trong project, không phải tái bản bảng rule của foundry. Chỉ deck và PDK được cấp phép, đúng revision, cùng kết quả run mới quyết định sign-off.

## 4. Ma trận rủi ro và việc cần xác nhận

| ID | Phát hiện cross-source (tĩnh) | Hành động / release blocker |
|---|---|---|
| X01 | PDF CTM max 15%, density deck kiểm 10%; tech metadata không thống nhất cách biểu diễn | Budget ≤10%, hỏi người quản lý PDK revision chính thức. Không disable/sửa deck để pass |
| X02 | CTM–VIA4 enclosure trong PDF khác tech/deck | Layout dùng mức bảo thủ phù hợp; PCell existing cần chạy DRC và xác nhận revision/waiver chính thức, không tự nới enclosure |
| X03 | Ghi chú PDF và kiểm tra deck/PCell không nhất quán về device/routing/dummy dưới MIM | Giữ vùng CTM sạch theo rule đang chạy, kiểm fill và stack; không coi routing blockage của PCell là DRC |
| X04 | Marker CTMDMY và map có chỗ chưa khớp giữa PDF/deck/PCell | Xác nhận mapping/layer-purpose và kiểm DR11363 trên GDS smoke |
| X05 | **DR71363**: mật độ VIA4 trên CTM; callback và cấu trúc via của tụ lớn có nguy cơ không đạt | Audit hình học C2 15×20 µm cho cận dưới khoảng 24 via, trong khi giả thiết hai hàng hiện có cho cận trên 14 hoặc 18 (tùy hướng). Đây là suy ra tĩnh, không phải kết quả DRC actual. Đếm via thật, chia tụ hoặc dùng cách bổ sung approved rồi chạy lại |
| X06 | NW–ACTIVE edge/spacing giữa nguồn mô tả và techfile có độ lệch nhỏ | Snap theo yêu cầu chặt hơn, kiểm pickup/well/body và run deck; không hạ rule tech |
| X07 | Min-width LPPH mô tả khác giữa tài liệu và CDF/tech | Dùng W≥3 µm cho thiết kế; kiểm Actual R, geometry, contact và temp/mismatch |
| X08 | Grid manufacturing, effective PCell và deck không hoàn toàn trùng | Chọn grid phù hợp tech, kiểm off-grid khi stream-out |
| X09 | DNW/RW rule ở các nguồn không đồng bộ | HOLD DNW/IO đặc thù đến khi lab xác nhận revision/marker |
| X10 | **nmos33/pmos33 Diff2=nil** ở PCell đang active; model naming CDF và card HV có khác biệt | Có nguy cơ thiếu marker thick-oxide và sai nhận diện LVS/model; chưa có DRC/LVS chứng minh. Chỉ core 1,8 V trong chặng này |
| X11 | **ATTACH 35 m5t** ở LVS: không khớp layer M5 trong stream/DRC và khai báo text; nhận label có thể sai | Dùng smoke pin text M1 ngoài CTM khi phù hợp, kiểm label M5 thật và xin deck authorized. Không tự sửa deck |
| X12 | Model _hung và nominal có khác biệt bin; HV mapping không khớp chắc chắn | Khóa nominal/skew/hash, kiểm effective section/bin, không dùng _hung chữa lỗi OP |
| X13 | Via enclosure và context wide metal/CTM khác nhau giữa các nguồn | Áp đúng context cho từng stack, chạy geometry/deck, kiểm connectivity |
| X14 | Không có kit PEX/xRC/xACT/QRC/Assura RC hoàn chỉnh hay executable antenna flow đủ trong sáu nguồn | C_par,BOT = Pending PEX; xin kit RC, antenna, fill/EM phù hợp. Không gọi LVS connectivity là PEX |

Bẫy bổ sung: ảnh Last_login đã có lỗi pickup trong quá trình thử PMOS; cần kiểm well/substrate contact vật lý và ERC, không coi bare PCell sạch DRC. Frame/pad data trong archive có tên gọi không phản ánh chắc chắn kích thước thực; audit geometry một khung cho CHIP 2,52×2,52 mm và 128 pad, nhưng không phải khung/pinout được chốt cho dự án. Không suy thư viện standard-cell/IO đầy đủ chỉ từ GDS có pad.

## 5. Kiến trúc và budget CTM (pre-design)

| Tầng kết nối | Số đích LIF | Crosspoint | Fan-in | PRE fan-out |
|---|---:|---:|---:|---:|
| 144 pixel → Hidden1 (16 patch 3×3 không chồng, 2 feature/patch) | 32 | 288 | 9 | 2 |
| Hidden1 → Hidden2 | 16 | 512 | 32 | 16 |
| Hidden2 → Output | 10 | 160 | 16 | 10 |
| Tổng | **58** | **960** | **32 max** | **16 max** |

Tracker mục tiêu STDP cả ba mảng, 144-bit input, bit/slot stagger, spike counter/argmax và chế độ học. Không suy đạt peak current/accuracy/area từ kiến trúc. Chưa lấy PASS transistor-level ROHM từ RTL/behavioral hoặc GF180.

Ví dụ budget dùng số pre-design của workbook dự án: 58 CMEM=100 fF, 58 CTIMER=65 fF, 960 CW (100/150/300 fF), nominal 1 fF/µm². Chưa gồm trace, dummy, ký sinh, routing và enclosure:

| CW (fF) | CTM nominal (µm²) | Diện tích CHIP tối thiểu (mm²) nếu budget 10% |
|---:|---:|---:|
| 100 | 105570 | 1.05570 |
| 150 | 153570 | 1.53570 |
| 300 | 297570 | 2.97570 |

Đây là tính toán diện tích lý tưởng, không phải floorplan đạt; cần dùng union CTM/CHIP thật, margin các tụ bổ sung/fill và layout constraints. Các tính toán cũ dùng 15% là lịch sử, phải re-budget.

## 6. Bàn giao Chặng 3 — layout/DRC/LVS/PEX

Nhóm layout khác phụ trách sau ngày 13/12. Không ghi PASS cho công việc nhóm chưa có bằng chứng.

1. Preflight đúng library/tech/deck/revision và tool build; xác nhận model hash, body tie thật, pin name/mapping, stream-out primary cell.
2. Smoke một nmos18 + mimcap nhỏ; dùng một cap-only companion với TOP/BOT riêng nếu cần tách parasitics. Kiểm size CDF và layout effective, well/substrate pickup, marker, stack/via/CTM; không routing cấm bên dưới capacitor.
3. Chạy DRC, rà RVE, count và log; fix nguyên nhân trên layout. Không sửa deck. Chạy LVS/ ERC với schematic/source đồng bộ, kiểm port/body/multiplicity/cap recognition; kiểm lỗi attach label bằng layout test.
4. Khi có kit được cấp phép, chạy PEX với LVS database tương ứng, RC corner/tool version/hash và representation MIM được xác nhận. Không double-count tụ intrinsic khi extracted netlist đã chứa MIM. Tách TOP/BOT và substrate/other terminal; đo coupling matrix và Rseries, AC 100 kHz/1 MHz với Vac=1 V ở TT; lưu phase/Re/Im và sign convention. C_par,BOT chỉ ghi khi thực sự trích xuất, **Pending PEX** ở thời điểm chốt. Không giả định parasitics bằng 0.
5. Trước khi clone thành 58 LIF/tile 960 crosspoint: leaf DRC/LVS/PEX, mismatch/loading/replica, net continuity và test PVT. Top-level cần density, antenna, EM/IR, level shifter, IO/pad/ESD, extracted functional test. Chưa có sign-off.

## 7. Bàn giao Chặng 4 — Bias và LIF

1. Khóa 3-corner nominal/skew, xác nhận effective CDF/model bin, thu logs và LUT ID, VTH, gm, gds, VDSAT, region, compliance ở dòng 10/200 nA và bias thực. Số liệu Chặng 1 sau audit đã có [báo cáo 84/84 VCSV](stage1_mosfet_3corner_summary.md), raw log vẫn cần đủ.
2. MIM nominal đã kiểm chứng [6/6 pre-layout](stage2_mim_ac_prelayout.md); dùng cho sizing, không thay PEX.
3. Tách reference ideal mirror khỏi reference/startup thực; tại thời điểm wrap-up [mirror PASS 3/3](stage4a_bias18_550n_mirror_3corner.md), beta-multiplier và dò RSET đã chạy, trim/startup/branch còn pending. Kết quả và bước tiếp theo chi tiết trong [wrap-up](daily_2026-12-13_wrapup.md).
4. Kiểm ICMR comparator ở SS 1,62 V quanh VREF=0,65 V, rồi L1 Integration, L2 Leak, L3 Threshold & Spike, L4 Self-Reset, L5 External Reset qua TT/SS/FF. Đo dòng nguồn/core power và tải, time/levels/threshold/chức năng theo spec project, không dùng timing pre-design hoặc pass GF180 như dữ liệu ROHM.
5. Khi có extracted RC, kiểm tra pre/post delta C, reset, leak, Vtrip, spike width/delay, dynamic loading, current/power, matching/layout margin; chưa ký PASS post-layout chỉ vì schematic chạy được.

## 8. Các mục phải xin xác nhận thêm từ quản lý PDK/lab

- Kit PEX/coupled RC cho BU40N1/MIM; executable antenna, fill và EM/IR flow, revision/hashes/deck đúng, license capability; quy tắc CTM 10/15, enclosure VIA4, CTMDMY, M5 ATTACH, DR71363.
- Xác nhận provenance nominal/variant, mapping/core vs HV/IO marker, official model TC/resistor/cap corners và MC/mismatch. Không dùng dữ liệu pA gần numerical floor làm bằng chứng leakage vật lý nếu chưa kiểm sensitivity.
- Bộ StdCell/IO/level shifter và padframe thông số được phê duyệt, library views & timing, layer stream mapping; quyền sử dụng theo NDA.
- Mỗi run cần local ID/date, tool build/security-clean trace, cell/view, effective W/L/m/C/R, VDD/temp/model sections, hash model/deck authorized, analysis options, warning/error/convergence và metrics. Phải đóng spec Bias 550 nA (absolute tolerance, load, compliance, startup), 5 test LIF, allowed post-PEX deltas trước sign-off.
- Chỉ đưa số liệu kết quả tự tạo và bản tổng hợp sạch vào repository Private; các gói PDK, file gốc, thông số/model/deck/PCell nguyên văn, full PDF/DOCX, raw log có server/license, ảnh, và GDS original/derived thuộc môi trường được cấp phép. Không dùng repo thay thế kho nguồn foundry.

**Kết luận:** Đủ nền tảng cho thiết kế core 1,8 V và smoke DRC/LVS, chưa đủ để chốt PEX/sign-off/MC/HV/top GDS. Layout do thành viên khác tiếp tục; Chặng 4 ưu tiên hoàn thiện reference/startup/branch và LIF18 theo đúng evidence, không nhảy qua gate.
