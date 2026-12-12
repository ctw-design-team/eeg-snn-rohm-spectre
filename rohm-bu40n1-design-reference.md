# ROHM BU40N1 — Ghi chú tham chiếu thiết kế

Ngày đối chiếu: 12/12/2026. Dự án EEG/SNN trên Cadence Virtuoso / Spectre APS, PDK vdecRO180PDK.

## 1. Model và process corner

Model chính bu40n1.mdl: ROHM BU40N1 (0.18 µm CMOS), BSIM3v3.2 LEVEL53, phiên bản 1.0, header ngày 2003-04-08, HSPICE 98.2. Bản văn bản cung cấp có 6730 dòng và 24 model card. Model skew bu40n1.skw có các section dưới đây.

| Corner | NMOS/P MOS 1,8 V | NMOS/PMOS 3,3 V |
|---|---|---|
| TT | NT / PT | HNT / HPT |
| SS | NS / PS | HNS / HPS |
| FF | NF / PF | HNF / HPF |
| SF | NS / PF | HNS / HPF |
| FS | NF / PS | HNF / HPS |

| Hiệu chỉnh model 1,8 V | SS | TT | FF |
|---|---:|---:|---:|
| tox (nm) | 3,37 | 3,20 | 3,03 |
| xl (nm) | +20,1 | 0 | −20,1 |
| xw (nm) | −30 | 0 | +30 |
| delvtn (mV) | +50 | 0 | −50 |
| delvtp (mV) | −65 | 0 | +65 |

PVT dự kiến cho core: SS −40 °C / 1,62 V; TT 27 °C / 1,80 V; FF 125 °C / 1,98 V. Nhiệt độ và nguồn là điều kiện kiểm chứng của dự án, được đặt riêng với process section. Bảng DC Bước 0 đo tại VDS = ±50 mV, VBS = 0; xem [kết quả ba corner](buoc-0-dc-corners.md) và [dcOp TT](buoc-0-nmos-pmos-tt.md).

## 2. Model bin tại W=1 µm, L=0,18 µm

| Bin | Lmin–Lmax (µm) | Wmin–Wmax (µm) | VTH0 tại TT (mV) | CDSCD |
|---|---|---|---:|---:|
| N.2 | 0,18–0,50 | 1–10,1 | +462,4 | −0,0001 |
| N.5 | 0,18–0,24 | 0,5–1 | +450,3 | −0,005353 |
| P.2 | 0,18–0,50 | 1–10,0 | −392,2 | −0,00009945 |
| P.5 | 0,18–0,24 | 0,5–1 | −352,4 | +0,0007266 |

W=1 µm nằm ở ranh giới bin. Warning CMI-2426 (CDSCD) khớp N.2/P.2; đây là bằng chứng gián tiếp về bin, cần đối chiếu model instance nếu cần xác nhận. VTH0 là tham số model; vth dcOp phụ thuộc điều kiện phân cực và các tham số khác. HDIF trong bốn bin là 0,27 µm; cần điều chỉnh theo hình học thực tế, kèm AD/AS và PD/PS theo diffusion layout.

## 3. Quy tắc layout đã đối chiếu

Nguồn: ROHM 0.18 µm CMOS Design Rules BU0.18 (BU40) N1, Revision 005, VDEC Rev 2.00, 04/12/2020, 79 trang (Rule.pdf). Tài liệu có đánh dấu ROHM Confidential; bản ghi đây là tóm tắt kỹ thuật phục vụ thiết kế.

| Loại MOS | Nguồn danh định | Giới hạn hoạt động tối đa theo bảng trang 4 | Định mức tuyệt đối |
|---|---:|---:|---:|
| Core 1,8 V | 1,80 V | 1,98 V | 2,50 V |
| MOS 3,3 V | 3,30 V | 3,63 V | 4,50 V |

| Rule | Nội dung | Giá trị (µm) | Trang |
|---|---|---:|---:|
| 301a | Lmin PMOS 1,8 V | 0,18 | 27 |
| 301b | Lmin NMOS 1,8 V | 0,18 | 27 |
| 209 | Wmin transistor | 0,22 | 24 |
| 202 | Khoảng cách diffusion | 0,28 | 24 |
| 206 | N-well bao phủ P+ diffusion | 0,44 | 24 |
| 304a | Khoảng cách poly trên diffusion không contact | 0,26 | 27 |
| 304d | Khoảng cách poly trên diffusion có contact | 0,38 | 27 |
| 305 | Poly kéo dài ngoài diffusion | 0,22 | 27 |
| 701 | Kích thước contact CO (min và max) | 0,22 | 38 |
| 702 | Khoảng cách contact thông thường | 0,26 | 38 |
| 704 | Khoảng cách contact trên AA đến gate PO | 0,16 | 38 |
| 801 | Wmin Metal1 | 0,22 | 39 |
| 802 | Khoảng cách Metal1 | 0,24 | 39 |

W/L=1/0,18 µm đạt giới hạn kích thước W/L đã đối chiếu. Chưa thực hiện DRC/LVS cho layout. Bước tiếp theo: testbench current mirror NMOS 1:1.
