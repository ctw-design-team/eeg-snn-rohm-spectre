# Đặc tuyến DC của NMOS M1

Ngày chạy: 10/12/2026. Testbench Cadence Virtuoso: tb_rohm_device. Trình mô phỏng: Spectre APS.

## Thiết lập

- M1: cell nmos18, thư viện vdecRO180PDK, model BSIM3v3. W = 1 µm, L = 180 nm.
- V0 giữ drain (net8) ở 50 mV. V1 đặt điện áp cho gate (net6) theo biến VGS. Source và bulk nối gnd!.
- Nhiệt độ 27 °C. Quét VGS từ 0 đến 1 V với bước 10 mV. Tín hiệu vẽ: /M1/D.

## Kết quả

| VGS | Dòng | Nguồn |
|---:|---:|---|
| 0,25 V | 1,51477 nA | Marker ViVA của /M1/D |
| 0,25 V | 1,515 nA | Độ lớn dòng qua V0 trong log dcOp |
| 1,00 V | 36,22 µA | Độ lớn dòng cực đại qua V0 trong log DC sweep |

Hai phép đọc tại 0,25 V khớp nhau theo độ chính xác hiển thị. V0 cấp riêng nhánh drain, nên độ lớn dòng qua V0 dùng để đối chiếu dòng drain.

Spectre hoàn tất phép quét với 0 lỗi, 4 cảnh báo và 4 thông báo. Log có cảnh báo CMI-2426 về tham số Cdscd = -100e-06 của M1.
