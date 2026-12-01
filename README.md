# WatchChip SoC — Đồng hồ Số Đa Chức Năng trên CPU MIPS32 (Verilog HDL)

> **Hệ thống trên chip (SoC) đồng hồ điện tử độ phân giải mili-giây (`1 ms`)**, tự thiết kế hoàn toàn bằng Verilog HDL chuẩn IEEE 1364-2005 và hợp ngữ MIPS32 — gồm **2 phiên bản lõi CPU** (**G1** đơn chu kỳ 2 pha & **G2** đường ống 5 tầng có Forwarding/Hazard/CP0), **23 module RTL**, **2.045/2.048 word firmware**, và **2 ứng dụng đồng hồ kết nối trực tiếp phần cứng mô phỏng RTL** (`WatchChip.exe` & Terminal ANSI).

![WatchChip.exe Light Theme qua 6 trạng thái thực tế](results/screenshots/watchchip_exe_grid.png)

---

## Tính năng nổi bật

- **Hai lõi MIPS32 tương thích nhị phân (`source/`):** Thực thi cùng tập **28 lệnh** (`alu.v`, `muldiv.v` chia khôi phục 33 chu kỳ, `bcd_unit.v` Double-Dabble, `CP0` ngắt chính xác tại `0x180`); chuyển đổi lõi cắm-và-chạy qua `G_CORE`.
- **Năm chế độ đồng hồ thật trên firmware (`firmware/*.s`, `2.045 / 2.048` word IMEM):**
  - **TIME:** 4 kiểu xem (`12h AM/PM`, `24h + cs`, `DD.MM.YYYY`, `W## DOW`) & **4 màu LED thật** (Đỏ, Lục, Lam, Vàng hổ phách).
  - **ALARM:** 4 kênh báo thức độc lập (`AL1..AL4`), Snooze +5 phút, chuông tròn giờ (`CH`) và tùy chọn thời lượng/tick định kỳ.
  - **STOPWATCH:** Đo `1/1000 s` (`H:MM:SS.mmm`), **0 ns Hardware Capture** bằng dây cứng `press`, hỗ trợ `09L` (1 ms) / `99L` (10 ms) & `SPL`/`GAP` triệt số `0` vô nghĩa.
  - **TIMER (`t1`) & CHESS CLOCK (`t2`):** Hẹn giờ đếm lùi (`STP0` hoặc đếm âm bù hai), plus Đồng hồ Cờ vua kép tới `99:59` với 3 thang động (`MM:SS` / `SS.cc` / `-S.cc`) tách vách ngăn `|`.
  - **SET:** 5 trang cấu hình thủ công với nhấp nháy `2 Hz` và lịch năm nhuận Gregorian (`2000..2099`).
- **Xác minh tự động toàn diện:** **28/28 unit testbench** (`system_tb.v`: **663/663 assertions PASS**), **Co-sim RTL ↔ Python ISS (`25`) ↔ MARS 4.5 (`19`)**, **9/9 bài hazard** khớp Icarus Verilog & ModelSim, **Yosys 0.66 DSE** và 4 thực nghiệm `E1'–E4'`.

---

## Cấu trúc thư mục (`envs/FAMI4344-DigitalClock/`)

```
├── source/        # 23 module Verilog HDL tổng hợp được (CPU G1/G2, SoC, ALU, 10 ngoại vi)
├── firmware/      # 12 tệp hợp ngữ MIPS32 sản xuất (main.s, mmio.inc, isr.s, 5 *_mode.s...)
├── tools/         # Trình dịch 2 lượt asm.py & bộ giải mã 31 ký tự 7 đoạn seg7_codec.py
├── results/       # Sản phẩm đồng hồ kết nối RTL thật:
│   ├── WatchChip.exe          # Ứng dụng Win32 C++17 (Light Theme mặc định, phím T đổi Dark)
│   ├── clock_terminal.py      # Đồng hồ Terminal ANSI 4 màu theo thanh ghi V_COLOR
│   ├── connector/             # Cầu nối vvp RTL: live_soc_tb.v & rtl_bridge.py
│   ├── gui_src/               # Mã nguồn Win32 C++17 & build_exe.py
│   └── screenshots/           # Ảnh chụp thực tế Light Theme & Terminal
└── testbench/     # Kho kiểm thử & benchmark hợp nhất:
    ├── hdl/                   # 30 testbench Verilog (system_tb.v: 663 checks, exp_*_tb.v)
    ├── programs/, vectors/    # Chương trình test & 9 bài tra tấn hazard / vector chuẩn
    ├── sim_tools/             # Python ISS, cosim_iss.py, cosim_mars.py, screen.py, run_unit.sh
    ├── benchmarks/, waveforms/# run_all.py sinh 7 JSON + 11 biểu đồ 300 DPI & 3 tệp .gtkw
    └── outputs/               # Dữ liệu JSON & biểu đồ kết quả mô phỏng RTL
```

---

## Cài đặt, Biên dịch & Chạy nhanh

### Yêu cầu môi trường
- **Icarus Verilog** (`iverilog` / `vvp` 12.0+ hoặc 14.0)
- **Python 3.10+** (thuần stdlib để dịch firmware & chạy đồng hồ; thêm `numpy`, `matplotlib` để tái lập biểu đồ)
- *(Tùy chọn)* **GTKWave** (xem sóng `.vcd`), **Yosys 0.66** (tổng hợp DSE), **MARS 4.5** & **ModelSim**, **g++ MinGW-w64** (nếu tự biên dịch lại `WatchChip.exe`)

### 1. Biên dịch firmware hợp ngữ sang mã máy IMEM
```bash
python tools/asm.py --aw 11 -o work/main.hex firmware/main.s
# Kết quả: 2045 / 2048 words
```

### 2. Chạy 2 ứng dụng đồng hồ kết nối Verilog thật (`results/`)
```bash
# Ứng dụng Windows Desktop (mặc định Light Theme; nhấn T hoặc click LIGHT [T] để đổi Dark)
.\results\WatchChip.exe

# Kiểm thử tự động GUI (xuất trạng thái & kiểm tra khung hình BMP)
.\results\WatchChip.exe --selftest work/exe_selftest.txt

# Ứng dụng Đồng hồ Terminal (4 màu LED ANSI trực tiếp từ phần cứng RTL)
python results/clock_terminal.py
python results/clock_terminal.py --selftest
```

### 3. Chạy kiểm thử hệ thống, đơn vị & tái lập benchmark
```bash
# Kiểm thử tích hợp 5 chế độ + 663 assertions (system_tb.v)
bash testbench/sim_tools/run_unit.sh system

# Chạy toàn bộ 28 bài unit + SoC regression
bash testbench/sim_tools/run_unit.sh all

# Co-simulation RTL từng chu kỳ với Python ISS (G1 & G2)
python testbench/sim_tools/cosim_iss.py --rand 0
python testbench/sim_tools/cosim_iss.py --g2 --rand 0

# Tái lập toàn bộ 7 JSON + 11 biểu đồ 300 DPI từ mô phỏng RTL
python testbench/benchmarks/run_all.py --all
```

---

## Hướng dẫn thao tác nhanh (4 nút vật lý)

| Phím | `TIME` | `ALARM` | `STOPWATCH` | `TIMER (t1 / t2 Chess)` | `SET (5 trang)` |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **`M`** | Chuyển sang `ALARM` | Chuyển `STOPWATCH` | Chuyển `TIMER` | Chuyển `SET` | Đổi Trang `0→4` rồi về `TIME` |
| **`A`** | 1× tắt chuông / 3× tắt toàn cục | Bật/tắt `AL1..4` / `CH` | Start / Pause | `t1`: Start/Resume · `t2`: Lượt Trái | Tăng giá trị / `09L↔99L` / `t1↔t2` |
| **`B`** | Đổi 4 view (`12h/24h+cs/Ngày/Tuần`) | Đổi kênh `AL1..4`, `CH` | Chạy: Lap `0 ns` · Dừng: Reset | 1× Pause · 3× Reset/Rematch | Chọn trường / `SPL↔GAP` |
| **`C`** | Đổi 4 màu LED (`Đỏ/Lục/Lam/Vàng`) | Sửa giờ / Reo: Snooze `+5p` | Đổi `09L↔99L` / Duyệt Lap | `t1`: Tắt còi & Dừng · `t2`: Lượt Phải | **Lưu & Thoát (Save & Exit)** |

> **Phím tắt bổ sung trên `WatchChip.exe`:** nhấn **`T`** (hoặc click **`LIGHT [T]`**) để đổi qua lại **Light Theme / Dark Theme**; **`1`/`2`/`4`** đổi tốc độ mô phỏng `1x/2x/4x`; **`Esc`/`Q`** để thoát.

---

## Tài liệu kỹ thuật chuyên sâu

Toàn bộ phần **cơ sở lý thuyết & công thức toán học (Iron Law, Amdahl, chia khôi phục, Double-Dabble, pipeline G2 & `G_BYPASS`, NCO bù trôi ppm, chống bóng ma `2 µs`)**, **bản đồ thanh ghi MMIO (`0xFFFFFF00..98`, bí danh `-256..-104($zero)`)**, **tập 28 lệnh MIPS32**, **kiến trúc firmware & đồng bộ UART cục bộ**, **bảng kết quả hồi quy / DSE Yosys 0.66**, và **phân công nhóm (`TV1..TV5`)** được trình bày đầy đủ tại:

👉 **[OVERVIEW.md — Tài liệu Kiến trúc, Lý thuyết & Kết quả Định lượng](OVERVIEW.md)**
