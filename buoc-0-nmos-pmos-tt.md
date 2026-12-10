# Bước 0 — Kết quả DC của NMOS và PMOS

Testbench: tb_rohm_device. PDK: vdecRO180PDK. Model: BSIM3v3. Simulator: Cadence Spectre APS. Điều kiện TT / 27 °C. Ngày chạy: 10/12/2026.

| Linh kiện | Cell | W | L | VDS | VBS |
|---|---|---:|---:|---:|---:|
| M1 | nmos18 | 1 µm | 180 nm | +50 mV | 0 V |
| M0 | pmos18 | 1 µm | 180 nm | −50 mV | 0 V |

## DC sweep

Dải quét 0–1 V, bước 10 mV. Biến quét VGS đặt VGS của NMOS và VSG của PMOS.

| Linh kiện | Tại 0,25 V | Tại 1,00 V |
|---|---:|---:|
| NMOS M1 | +1,51477 nA (marker /M1/D) | 36,22 µA (độ lớn cực đại qua V0 trong log sweep) |
| PMOS M0 | −657,857 pA (marker /M0/D) | −7,02462 µA (marker /M0/D) |

## Điểm làm việc dcOp

| Linh kiện | VGS | ID | vth | gm | gds | gm/ID hiển thị | rout | self_gain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M1 | +250 mV | +1,515 nA | +556,8 mV | 48,86 nS | 4,481 nS | 32,26 V⁻¹ | 223,2 MΩ | 10,9 |
| M0 | −250 mV | −657,8 pA | −431,2 mV | 19,9 nS | 5,193 nS | 30,26 V⁻¹ | 192,6 MΩ | 3,832 |

Nguồn: bảng OP của từng transistor trong ADE và marker ViVA. Kết quả dcOp và sweep tại điểm quét 0,25 V khớp theo độ chính xác hiển thị.

Lần chạy hai transistor kết thúc với 0 lỗi, 12 cảnh báo và 5 thông báo. Log ghi 197 cảnh báo lặp bị ẩn. CMI-2426 báo Cdscd = -100e-06 cho M1 và -99.45e-06 cho M0. SPECTRE-17101 liên quan tùy chọn checklimitdest=psf.
