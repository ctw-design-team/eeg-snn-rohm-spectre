# Changelog

## 2026-12-12
- Chốt kiến trúc 144→32→16→10, 58 LIF, 960 STDP crosspoints, core 1.8 V / I/O 3.3 V.
- MOS DC thực chạy: ba corner ở |VDS|=50 mV, |VGS|=250 mV. Bước 0 vẫn mở.
- LIF18 pre-design V0.1→V0.2: bias step-down, VREF 0.65 V, kế hoạch MOS sweep nhanh, CW 100/150/300 fF; chưa Spectre.
- RTL V0.1→V0.2: preset dài 64 CLK; V0.3: SPI set burst, 16-burst regression, 6/6 PASS, generic Yosys check 0 lỗi.
- Behavioral V0.1→V0.2: multi-burst + STDP soft-bound; V0.3 common POST 100 ns, output current giảm, shunt bus; 74.44% accuracy, 8.61% TIE; Gate accuracy chưa đạt.
- Mini vectors V0.2: [5,0]/[0,8] Python; giữ nhãn V0.2, chưa Spectre.
- NDA: workbook xuất đã bỏ ghi chú công nghệ chi tiết; không lưu file gốc PDK.
