# Báo cáo Chặng 1 — Đặc tuyến MOSFET ROHM 0,18 µm (3 corner)

**Ngày đo:** 13/12/2026 · **Phạm vi:** pre-layout, Cadence Virtuoso / Spectre APS, thiết bị 1,8 V, W = 1,00 µm.

**Trạng thái: PASS dữ liệu đặc tuyến, chờ xác nhận log Spectre (VDD, temp, corner, errpreset=conservative).**

Đây là số liệu mô phỏng do nhóm xuất từ ViVA, không phải kết quả đo chip silicon, không phải sign-off và không phải kết quả mô phỏng mới trên máy ngoài lab. Nhãn corner, kích thước và điều kiện bias dựa trên quy trình lab và tên file; VCSV không chứng minh độc lập VDD, nhiệt độ, section model hay cấu hình solver.

## 1. Phạm vi và kiểm tra dữ liệu

| Corner | VDD mục tiêu (V) | Temp mục tiêu (°C) | Điểm/file | VCSV độc lập | Điểm dữ liệu | Trạng thái |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TT | 1.80 | 27 | 1801 | 28 | 50428 | PASS dữ liệu |
| SS | 1.62 | -40 | 1621 | 28 | 45388 | PASS dữ liệu |
| FF | 1.98 | 125 | 1981 | 28 | 55468 | PASS dữ liệu |

Tổng: **84/84 VCSV độc lập, 18/18 nhóm đặc tuyến, 151.284 điểm dữ liệu**. Nhận 85 file; loại một bản ID logarithmic trùng từng điểm với ID gốc. Mỗi corner có 4 nhóm OP × 6 file và 2 nhóm ID–VDS × 2 điểm bias = 28 file. Trục quét 0 đến giới hạn VDD tương ứng, bước 1 mV, đủ điểm, không NaN/Inf; các đường |ID| tăng đơn điệu. Sáu tham số OP: id, vth, gm, gds, vdsat, region.

| Nhóm dữ liệu | TT | SS | FF |
| --- | ---: | ---: | ---: |
| NMOS L018 — ID–VGS/OP | PASS | PASS | PASS |
| NMOS L100 — ID–VGS/OP | PASS | PASS | PASS |
| PMOS L018 — ID–VGS/OP | PASS | PASS | PASS |
| PMOS L100 — ID–VGS/OP | PASS | PASS | PASS |
| NMOS L100 — ID–VDS (10/200 nA) | PASS | PASS | PASS |
| PMOS L100 — ID–VDS (10/200 nA) | PASS | PASS | PASS |

## 2. Kiểm chứng ID–VDS tại |VDS| = 0,9 V (L = 1,00 µm)

Sai số dòng = 100 × (|ID thực tế| / ID mục tiêu − 1). Ngưỡng kiểm tra sơ bộ ±1%; gds từ độ dốc sai phân trung tâm tại 0,9 V được đối chiếu gds OP nội suy, cùng ngưỡng ±1%. ID giữ dấu nguyên bản; PMOS có dòng âm.

| Corner | MOS | Mục tiêu (nA) | ID đo (nA) | Sai số ID (%) | gds OP (nS) | gds độ dốc (nS) | Sai lệch gds (%) | KQ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TT | NMOS | 10 | 10.001265 | +0.01265 | 2.290536 | 2.292416 | +0.08210 | PASS |
| TT | NMOS | 200 | 199.797445 | -0.10128 | 40.382427 | 40.347720 | -0.08595 | PASS |
| TT | PMOS | 10 | -10.010995 | +0.10995 | 0.413996 | 0.416375 | +0.57467 | PASS |
| TT | PMOS | 200 | -199.810418 | -0.09479 | 7.930019 | 7.924633 | -0.06791 | PASS |
| SS | NMOS | 10 | 9.999118 | -0.00882 | 3.072074 | 3.073258 | +0.03853 | PASS |
| SS | NMOS | 200 | 200.208631 | +0.10432 | 54.055212 | 54.107378 | +0.09650 | PASS |
| SS | PMOS | 10 | -10.006068 | +0.06068 | 0.507944 | 0.510160 | +0.43629 | PASS |
| SS | PMOS | 200 | -200.172463 | +0.08623 | 9.622631 | 9.632592 | +0.10352 | PASS |
| FF | NMOS | 10 | 10.009140 | +0.09140 | 1.513359 | 1.516892 | +0.23343 | PASS |
| FF | NMOS | 200 | 199.941421 | -0.02929 | 26.995746 | 26.990875 | -0.01804 | PASS |
| FF | PMOS | 10 | -9.999567 | -0.00433 | 0.321024 | 0.323526 | +0.77934 | PASS |
| FF | PMOS | 200 | -199.939105 | -0.03045 | 6.237629 | 6.238281 | +0.01045 | PASS |

12/12 điểm dòng PASS; sai số tuyệt đối lớn nhất 0.10995%; sai lệch gds tuyệt đối lớn nhất 0.77934%.

## 3. Bảng lookup Bias/LIF18 — L = 1,00 µm

Điện áp Gate được nội suy tuyến tính trên đặc tuyến |ID|–|VGS| tại |VDS| = 0,9 V. Các OP liên tục nội suy trên cùng lưới VGS; mã region lấy khi hai điểm kẹp cùng mã, không nội suy mã enum. ro = 1/gds; gm/|ID| dùng dòng mục tiêu. VGS, VTH, VDSAT trình bày độ lớn để so sánh NMOS/PMOS; với PMOS điện áp vật lý VGS và VDS có dấu âm.

| Corner | MOS | \|ID\| (nA) | \|VGS\| (mV) | \|VTH\| (mV) | \|VDSAT\| (mV) | gm (µS) | gds (nS) | gm/\|ID\| (V⁻¹) | ro (MΩ) | region | Vcomp min (mV) | Vcomp max (mV) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TT | NMOS | 10 | 292.832 | 475.173 | 37.214 | 0.267478 | 2.290536 | 26.7478 | 436.579 | 3 | 681.863 | 1117.885 |
| TT | NMOS | 200 | 421.348 | 475.173 | 48.707 | 4.085364 | 40.382427 | 20.4268 | 24.763 | 3 | 658.286 | 1153.581 |
| TT | PMOS | 10 | 336.363 | 364.833 | 43.531 | 0.272260 | 0.413996 | 27.2260 | 2415.480 | 3 | 167.699 | ≥1800* |
| TT | PMOS | 200 | 458.948 | 364.833 | 92.050 | 3.952558 | 7.930019 | 19.7628 | 126.103 | 2 | 205.659 | ≥1800* |
| SS | NMOS | 10 | 425.009 | 596.946 | 28.695 | 0.293808 | 3.072074 | 29.3808 | 325.513 | 3 | 737.761 | 1063.100 |
| SS | NMOS | 200 | 542.854 | 596.946 | 36.912 | 4.634646 | 54.055212 | 23.1732 | 18.500 | 3 | 711.695 | 1081.189 |
| SS | PMOS | 10 | 476.684 | 507.986 | 34.880 | 0.337010 | 0.507944 | 33.7010 | 1968.721 | 3 | 188.589 | ≥1620* |
| SS | PMOS | 200 | 580.459 | 507.986 | 78.760 | 4.385744 | 9.622631 | 21.9287 | 103.922 | 2 | 210.256 | ≥1620* |
| FF | NMOS | 10 | 134.664 | 320.059 | 49.804 | 0.219373 | 1.513359 | 21.9373 | 660.782 | 3 | 566.538 | 1224.620 |
| FF | NMOS | 200 | 284.715 | 320.059 | 67.242 | 3.565162 | 26.995746 | 17.8258 | 37.043 | 3 | 536.627 | 1275.075 |
| FF | PMOS | 10 | 161.011 | 184.799 | 56.241 | 0.209294 | 0.321024 | 20.9294 | 3115.033 | 3 | 161.767 | ≥1980* |
| FF | PMOS | 200 | 314.918 | 184.799 | 111.104 | 3.346752 | 6.237629 | 16.7338 | 160.317 | 2 | 202.316 | ≥1980* |

### 3.1. Định nghĩa Vcomp ±5%

Vcomp min là |VDS| thấp nhất tại đó |ID| đạt 95% dòng mục tiêu; Vcomp max là |VDS| tại 105% dòng mục tiêu. Cả hai lấy nội suy tuyến tính trực tiếp từ đường ID–VDS ở bias Gate tương ứng, không dùng VDSAT làm xấp xỉ. Khoảng [min, max] là vùng dòng nằm trong ±5% quanh dòng mục tiêu (10 hoặc 200 nA), bao gồm điểm 0,9 V. Dấu *: vẫn nằm trong dải tới cuối sweep, chưa thấy biên trên; không ngoại suy ngoài VDD mục tiêu. Vcomp là đặc tính nguồn dòng một transistor tại bias cố định, chưa bao gồm headroom mirror/bias hoặc sai số mismatch.

## 4. Bảng OP tham chiếu bổ sung — L = 0,18 µm

| Corner | MOS | ID magnitude (nA) | VGS magnitude (mV) | VTH magnitude (mV) | VDSAT magnitude (mV) | gm (µS) | gds (nS) | gm/ID magnitude (V⁻¹) | ro (MΩ) | region |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TT | NMOS | 10 | 282.406 | 553.395 | 43.853 | 0.313536 | 6.587560 | 31.3536 | 151.801 | 0 |
| TT | NMOS | 200 | 385.771 | 553.395 | 44.996 | 5.191204 | 126.412201 | 25.9560 | 7.911 | 3 |
| TT | PMOS | 10 | 310.698 | 415.521 | 42.997 | 0.288544 | 7.931523 | 28.8544 | 126.079 | 3 |
| TT | PMOS | 200 | 420.103 | 415.521 | 56.465 | 5.131465 | 144.255733 | 25.6573 | 6.932 | 2 |
| SS | NMOS | 10 | 416.494 | 658.977 | 33.437 | 0.371160 | 6.502529 | 37.1160 | 153.786 | 0 |
| SS | NMOS | 200 | 509.708 | 658.977 | 34.397 | 5.447695 | 122.565392 | 27.2385 | 8.159 | 3 |
| SS | PMOS | 10 | 460.176 | 550.799 | 33.791 | 0.360062 | 8.262726 | 36.0062 | 121.025 | 3 |
| SS | PMOS | 200 | 549.451 | 550.799 | 47.576 | 6.093340 | 144.883477 | 30.4667 | 6.902 | 3 |
| FF | NMOS | 10 | 113.689 | 420.318 | 59.267 | 0.244156 | 6.469501 | 24.4156 | 154.571 | 3 |
| FF | NMOS | 200 | 241.913 | 420.318 | 60.766 | 4.378441 | 126.092728 | 21.8922 | 7.931 | 3 |
| FF | PMOS | 10 | 117.896 | 245.471 | 56.468 | 0.221842 | 7.470080 | 22.1842 | 133.867 | 3 |
| FF | PMOS | 200 | 259.172 | 245.471 | 69.503 | 4.040729 | 138.678714 | 20.2036 | 7.211 | 2 |

Không có sweep ID–VDS tại L018 theo phạm vi này; không suy diễn Vcomp cho L018.

## 5. Nguồn dữ liệu, giới hạn và bước tiếp theo

- Tên file OP: `{NMOS,PMOS}_{TT,SS,FF}_{L018,L100}_{ID,VTH,GM,GDS,VDSAT,REGION}.vcsv` (riêng `NMOS_TT_L018_REGION (1).vcsv` là tên tệp nguồn thực tế).
- Tên file ID–VDS: `{NMOS,PMOS}_{TT,SS,FF}_L100_IDVDS_{10nA,200nA}.vcsv`.
- Mô phỏng ID–VGS/OP sử dụng |VDS| = 0,9 V theo quy trình lab; nguồn NMOS tham chiếu GND, PMOS tham chiếu VDD. Mỗi VCSV được đọc trực tiếp, giữ nguyên dấu dòng, không điền số giả.
- Chưa xác nhận độc lập log Spectre của từng nhóm: VDD thực tế, temp, corner và `errpreset=conservative`; cần đối chiếu trước sign-off. Cũng chưa kiểm chứng mismatch, Monte Carlo, post-layout, độ tin cậy hoặc PVT đầy đủ mọi tổ hợp.
- Dữ liệu này dùng làm lookup khởi điểm cho Bias 550 nA và LIF18; cần kiểm chứng schematic thực tế ở các corner, kể cả headroom và sai số dòng.
- **NDA:** Báo cáo chỉ chứa thống kê và số liệu tổng hợp từ mô phỏng của nhóm; không kèm VCSV gốc, PDK, model card, techfile, rule deck hoặc tài liệu ROHM/VDEC.

