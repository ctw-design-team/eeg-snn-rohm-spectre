# ROHM180 Synapse / STDP Rev E — PRE-DESIGN

Chờ sign-off Cadence Spectre / DRC / LVS / PEX. Ngày phiên 14/12/2026. Không phải PDK hay netlist OA gốc.

## Dùng trên Cadence Virtuoso (tai_eeg_snn)

Đọc báo cáo MD và workbook, mở MOS_sizing.csv, MIM_sizing.csv, LPPH_sizing.csv; dựng các leaf/subckt theo ROHM180_syn18_stdp18_v02.spice. Bảng D/G/S/B, W/L/m, model bin, hình học diffusion được khai rõ. Dùng VDD/GND; VSRC chỉ là rail nội bộ. MIM trong SPICE là phần tử lý tưởng tương đương dung lượng nominal CDF; đặt unit vật lý đúng W/L và nhân số unit. Dùng paired drain ở mạng fan-in, không tự bỏ AD/PD. Guard và current budget là thành phần bắt buộc của Rev E. Kiểm từng VIA4 bằng DRC/PEX. Không quy đổi kết quả thành chứng nhận sign-off.

## Tái lập riêng tại lab có quyền sử dụng PDK

Python 3 + numpy + scipy + pandas; thư viện libngspice 44.2 shared (NGSPICE_LIB có thể chỉ đường dẫn tuyệt đối). Cần archive ROHM cấp phép có đúng hai SHA-256 trong model_fingerprint.json. Không cung cấp archive/model; bộ chạy chuyển biểu thức và LEVEL53→49 trong RAM, không ghi card ra file. LIF là reconstruction Chặng A (r5-C7), SHA-256 kiểm bắt buộc, không phải OA Cadence. Các lệnh dưới đây ghi CSV của thiết kế vào thư mục con của reproduce, không gửi ra mạng.

```sh
cd reproduce
export ROHM_ARCHIVE=/licensed/path/rohm018_cadence.zip
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
# export NGSPICE_LIB=/path/to/libngspice.so.0
python3 sim.py
python3 refs.py
python3 budget_curve.py
python3 verify_budget.py stress
python3 fan_fresh.py
python3 sample_stdp.py
python3 sample_guard_E.py
python3 quick_checks_C.py group
python3 test_guard_E.py
python3 quick_full_E.py full
python3 post32_samples.py
python3 retention_E.py
python3 read_disturb.py
python3 export_final_check.py
# Optional: regenerate circuit-only leaf cells + sizing tables into generated/
python3 gen_cells.py
```

- refs.py: OP rail và tải refbank. Có sẵn bảng OP đo thật để kiểm tra.
- budget_curve.py: DC reverse, Q/I 21 VW × 5 góc, AC fan-in 32 (khởi tạo mới từng điểm VMEM); verify_budget.py stress: 32 synapse với LIF r5-C7; fan_fresh.py: kiểm đối chứng diffusion.
- sample_stdp.py: trace transistor-level với tải gate AC đã đo, 3 tầng × 5 góc. sample_guard_E.py: writer/CW/guard thật nhận mẫu trace, 225 transient; không dùng DC estimate thay kết quả.
- quick_checks_C.py: driver VG0/PTR thật, 4 trace đồng thời. test_guard_E.py: comparator và clamp/ALT32. quick_full_E.py: 16 writer ghép trace tại 5 góc, 32 writer ghép trace tại TT/SF/FS. post32_samples.py: SS/FF, 32 writer thật nhận mức sampled loaded trace (không phải transient nối trace thật cùng cả 32 writer). Ca direct 32 SS/FF còn phải kiểm lại Spectre, không ghi PASS direct.
- retention_E.py: 1 ms quiet FF + 12 PRE inference (LEARN=0), 3 giá trị gmin. read_disturb.py và syn_gate_revA.py chỉ so ứng viên cũ (đã loại) với thiết kế follower luôn bias. export_final_check.py kiểm netlist bàn giao, preset DC và pulse syn/guard.
- Bảng CSV `results/` có phương pháp, đơn vị, các kiểm còn HOLD; `Earlier_*` và `Fanin32_leaf_control` là số đối chứng/debug, không lấy làm kết quả Rev E. Không trộn kết quả phân rã với direct; không ngoại suy retention > thời gian đã mô phỏng.

Các lệnh chính là mã kiểm chứng đã dùng trong phiên, điều chỉnh đường dẫn thư mục đóng gói, loại các benchmark cũ không dùng và khóa tiến trình trực tiếp POST32 theo các ca đã hoàn thành. Hiệu lực số liệu căn cứ CSV lưu kèm; khi dùng phiên bản ngspice/solver khác phải so lại tolerance. Nếu gặp lỗi solver, không tự đổi thành PASS. Chạy toàn bộ có thể rất lâu; không đưa bất kỳ raw model/PDK/log nào vào repo.

## Integrity

SHA256SUMS kiểm mọi file trong ZIP; `sha256sum -c SHA256SUMS` (tại thư mục giải nén). Model fingerprints riêng để đối chiếu tại lab. File MD/XLSX/ZIP là bàn giao pre-design, không commit/push GitHub trong phiên này.
