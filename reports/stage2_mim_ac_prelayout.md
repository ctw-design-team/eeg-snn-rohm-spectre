# Báo cáo Chặng 2 — Đo AC tụ MIM pre-layout ROHM 0,18 µm

**Ngày mô phỏng** 13/12/2026. **Cell testbench** `tai_eeg_snn/tb_rohm_mim_ac/schematic`. **Công cụ** Cadence Virtuoso / Spectre APS.

**Trạng thái: PASS 6/6 điểm AC pre-layout; C_par,BOT — Pending PEX.**

Kết quả được tính từ ba bộ dữ liệu VCSV (mỗi bộ hai tần số) cùng netlist và log Spectre do nhóm cung cấp từ lần chạy đã hiệu chỉnh nguồn AC. Phạm vi báo cáo là xác nhận mô hình điện dung nominal ở schematic, chưa phải số liệu đo trên chip hoặc kết quả post-layout.

## 1. Điều kiện mô phỏng

| Thuộc tính | Thiết lập đã xác nhận |
| --- | --- |
| Công nghệ | ROHM 0,18 µm |
| Thiết bị | MIM `mimcap` trong schematic |
| Corner cấu hình | TT — NT/PT |
| Nhiệt độ | 27 °C |
| Nguồn kích AC | DC = 0 V, Vac = 1 V, phase = 0° trên cả ba nhánh |
| Analysis | AC, quét tuyến tính |
| Start / Stop / Step | 100 kHz / 1 MHz / 900 kHz |
| Điểm giải trên mỗi mẫu | 2 (100 kHz, 1 MHz) |
| Tín hiệu được lưu | `/C0/PLUS`, `/C1/PLUS`, `/C2/PLUS` (dòng điện phức) |

Mô hình trong lần chạy này không có transistor. NT/PT là section NMOS/PMOS được khai báo trong thiết lập TT, không chứng minh tụ MIM có biến thiên process corner.

| Mẫu | W (µm) | L (µm) | Diện tích (µm²) | C nominal (fF) |
| --- | ---: | ---: | ---: | ---: |
| C0 | 5 | 5 | 25 | 25 |
| C1 | 10 | 10 | 100 | 100 |
| C2 | 15 | 20 | 300 | 300 |

## 2. Phương pháp trích xuất và kết quả 6/6 điểm

Dùng thành phần ảo của dòng điện qua chân dương của tụ. Với biên độ điện áp AC bằng 1 V và quy ước dòng vào chân dương, các công thức là:

- `C = abs(Im(I)) / (2πf × Vac)` (F).
- `C_fF = C × 10^15` (fF).
- `Mật độ C = C_fF / (W × L)` (fF/µm²), với W, L tính theo µm.

| Mẫu | W × L (µm) | Area (µm²) | Tần số | Re(I) (A) | Im(I) (A) | C trích xuất (fF) | C/Area (fF/µm²) | Kết quả |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| C0 | 5 × 5 | 25 | 100 kHz | 0 | 1.570796326794897e-08 | 25,000 | 1,000 | PASS |
| C0 | 5 × 5 | 25 | 1 MHz | 0 | 1.570796326794897e-07 | 25,000 | 1,000 | PASS |
| C1 | 10 × 10 | 100 | 100 kHz | 0 | 6.283185307179586e-08 | 100,000 | 1,000 | PASS |
| C1 | 10 × 10 | 100 | 1 MHz | 0 | 6.283185307179586e-07 | 100,000 | 1,000 | PASS |
| C2 | 15 × 20 | 300 | 100 kHz | 0 | 1.884955592153876e-07 | 300,000 | 1,000 | PASS |
| C2 | 15 × 20 | 300 | 1 MHz | 0 | 1.884955592153876e-06 | 300,000 | 1,000 | PASS |

Trong bảng, các giá trị điện dung và mật độ dùng dấu phẩy thập phân; dòng điện giữ ký pháp khoa học của dữ liệu VCSV.

**Sanity check** 6/6 điểm có Re(I) = 0 A, |Im(I)| tăng 10 lần khi f tăng 10 lần. Điện dung và mật độ ở cả hai tần số khớp giá trị nominal đến độ phân giải hiển thị 0,001 fF và 0,001 fF/µm². Sai số tương đối do tính toán số dấu phẩy động nhỏ hơn 10^-10 %, không đáng kể đối với kiểm tra này.

## 3. Kiểm tra log Spectre

| Hạng mục | Giá trị xác nhận | Đánh giá |
| --- | --- | --- |
| Corner thiết lập | TT — NT/PT | PASS |
| Temperature | 27 °C (tnom = 27 °C) | PASS |
| Nguồn kích | Vac = 1 V, DC = 0 V, phase = 0° | PASS |
| AC frequency | 100 kHz và 1 MHz (step = 900 kHz) | PASS |
| Circuit inventory | 3 capacitor, 3 vsource | PASS |
| Simulator | Spectre APS | PASS |
| Dung sai | reltol = 1e-3, vabstol = 1e-6 V, iabstol = 1e-12 A | Đã ghi nhận |
| Errors | 0 | PASS |
| Warnings | 1 — SPECTRE-17101 | Đã ghi nhận |
| Notices | 3 | Đã ghi nhận |
| Wall clock elapsed | 3,86 s | Hoàn tất |

Warning SPECTRE-17101 liên quan đến cảnh báo ngừng hỗ trợ tùy chọn `checklimitdest=psf` ở các phiên bản tương lai. Lần chạy cuối không còn cảnh báo CMI-2221 về tần số nguồn sine bằng 0. Nguồn được chuyển sang dạng DC với tham số kích AC bằng 1 V. Không có lỗi mô phỏng.

## 4. Kết luận kỹ thuật và giới hạn

- Trong netlist schematic của testbench đã chạy, `mimcap` được biểu diễn bằng phần tử capacitor lý tưởng hai cực, với giá trị C nominal khai báo theo diện tích. Đây là phạm vi mô hình thực tế được quan sát ở lần chạy này.
- Mật độ điện dung nominal đã kiểm chứng là **1,00 fF/µm²** cho cả ba kích thước và hai tần số. Kết quả xác nhận nhất quán của mô hình schematic và phép đo AC; chưa xác nhận mật độ điện dung thực tế trên silicon, biến thiên corner hoặc ký sinh layout.
- **C_par,BOT: Pending PEX.** Netlist pre-layout không có phần tử riêng mô hình hóa điện dung ký sinh từ bản cực dưới đến substrate/reference. Không gán C_par,BOT một giá trị số ở chặng này. Cần xác nhận rule deck PEX, các nút tham chiếu và khả năng tách điện dung ký sinh sau layout.
- Mẫu thứ 3 C2 phải được ghi đúng trong sheet MIM là **15 × 20 µm, 300 µm², C nominal = 300 fF**. Không dùng kích thước cũ bị lệch khi tính diện tích hoặc mật độ.

## 5. Trạng thái bàn giao sang Chặng 3

| Hạng mục | Trạng thái |
| --- | --- |
| C_MIM pre-layout, 3 mẫu × 2 tần số | **PASS 6/6** |
| Mật độ C_MIM nominal tại TT 27 °C | **1,00 fF/µm² — PASS** |
| C_par,BOT | **Pending PEX** |
| Smoke DRC / LVS / PEX | Chưa chạy trong phạm vi báo cáo này |
| AC post-layout và so sánh pre/post | Pending PEX |

Giá trị C_MIM nominal có thể dùng làm đầu vào khởi điểm để sizing tụ màng LIF18 và tụ trọng số CW (100 / 150 / 300 fF), tương ứng diện tích MIM lý tưởng khoảng 100 / 150 / 300 µm². Diện tích tổng layout, enclosure, spacing, routing và các ký sinh vẫn phải được xác nhận ở Chặng 3.

## 6. Nguồn dữ liệu và NDA

- Nguồn: các đoạn VCSV dòng phức `/C0/PLUS`, `/C1/PLUS`, `/C2/PLUS` được xuất từ ViVA; netlist testbench và log Spectre của lần chạy kết thúc lúc 16:40:22 ngày 13/12/2026. Bảng ở mục 2 giữ đủ sáu cặp tần số–dòng phức gốc, vì vậy không cần commit thêm ba file VCSV.
- Commit chỉ chứa báo cáo Markdown và số liệu kết quả do nhóm mô phỏng, không kèm netlist gốc, log gốc, thông tin máy chủ/license, PDK ROHM/VDEC, model card, SKILL PCell, techfile, rule deck, hoặc tài liệu Rule.pdf.
