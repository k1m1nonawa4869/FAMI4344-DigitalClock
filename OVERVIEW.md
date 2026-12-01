# WatchChip SoC — Tài liệu Kỹ thuật Chi tiết (OVERVIEW)

> Tài liệu bổ trợ kỹ thuật cho [README.md](README.md): trình bày cơ sở lý thuyết, kiến trúc vi mạch, bản đồ thanh ghi MMIO, tập 28 lệnh MIPS32, chi tiết 5 chế độ đồng hồ, kiến trúc firmware + ngắt CP0 + đồng bộ UART cục bộ, bảng tổng hợp kết quả hồi quy / DSE Yosys 0.66 và phân công thành viên (`TV1`–`TV5`).

---

## Mục lục

1. [Tổng quan bài toán đồng thiết kế Phần cứng -- Phần mềm](#1-tổng-quan-bài-toán-đồng-thiết-kế-phần-cứng--phần-mềm)
2. [Cơ sở lý thuyết & công thức định lượng](#2-cơ-sở-lý-thuyết--công-thức-định-lượng)
3. [Kiến trúc phần cứng SoC, bản đồ MMIO & tập 28 lệnh MIPS32](#3-kiến-trúc-phần-cứng-soc-bản-đồ-mmio--tập-28-lệnh-mips32)
4. [Chi tiết 5 chế độ vận hành & thuật toán ứng dụng](#4-chi-tiết-5-chế-độ-vận-hành--thuật-toán-ứng-dụng)
5. [Kiến trúc firmware, ngắt CP0 & đồng bộ giờ cục bộ qua UART](#5-kiến-trúc-firmware-ngắt-cp0--đồng-bộ-giờ-cục-bộ-qua-uart)
6. [Tổng kết kiểm thử 3 lớp, CPI/Amdahl, DSE Yosys & thí nghiệm E1'--E4'](#6-tổng-kết-kiểm-thử-3-lớp-cpiamdahl-dse-yosys--thí-nghiệm-e1-e4)
7. [Phân công nhiệm vụ & bản đồ đóng góp (`TV1`–`TV5`)](#7-phân-công-nhiệm-vụ--bản-đồ-đóng-góp-tv1tv5)

---

## 1. Tổng quan bài toán đồng thiết kế Phần cứng -- Phần mềm

WatchChip giải quyết bài toán xây dựng đồng hồ điện tử đeo tay đa chức năng chuẩn tới **1 ms** ($10^{-3}\text{ s}$) trên vi xử lý MIPS32 tự thiết kế. Để đồng hồ không trôi quá $1\text{ ms}$ mỗi giờ ($3\,600\text{ s}$), sai số tương đối cho phép tối đa là:

$$\frac{1\text{ ms}}{3\,600\text{ s}} \approx 0{,}28\text{ ppm}$$

trong khi thạch anh thông thường lệch khoảng $\pm 50\text{ ppm}$ ($\approx 4{,}32\text{ s/ngày}$). Đồng thời, ở tần số đồng hồ đeo tay $32{,}77\text{ kHz}$ ($D = 1\,526$), nếu CPU tự đếm giờ hay thăm dò (polling) nút bấm thể thao bằng phần mềm, trễ vòng lặp/ngắt sẽ vượt ngưỡng 1 ms. Do đó, WatchChip áp dụng phân chia Phần cứng -- Phần mềm:

- **Phần cứng RTL (`source/`, 23 module đồng bộ tại `50 MHz`):** Đếm nhịp phân số NCO (`timebase.v`), duy trì lịch ngày--giờ kèm thanh ghi bóng chống rách dữ liệu lúc nửa đêm (`rtc_core.v`), lọc rung phím 2-FF + FSM `10 ms` (`buttons.v`), chốt vòng Stopwatch `0 ns` bằng đường dây cứng `press` (`stopwatch_core.v`), chia khôi phục 33 chu kỳ (`muldiv.v`), đổi Double-Dabble (`bcd_unit.v`), quét LED chống bóng ma `2 µs` (`seg7_scan.v`), còi PWM (`beeper.v`), UART 115200 8N1 (`uart.v`) và ngắt `CP0` (`irq_ctrl.v`).
- **Phần mềm nhúng (`firmware/`, `2\,045 / 2\,048` word IMEM):** Định tuyến giao diện 5 chế độ (`TIME`, `ALARM`, `STOPWATCH`, `TIMER`/Cờ vua, `SET`), định dạng hiển thị LED 7 đoạn, xử lý lịch năm nhuận Gregorian và hiệu chỉnh hệ số `CAL` từ các mốc UART cục bộ.

---

## 2. Cơ sở lý thuyết & công thức định lượng

### 2.1. Phương trình hiệu năng CPU (Iron Law) & Định luật Amdahl

$$T_{\text{CPU}} = \text{IC} \times \text{CPI} \times T_{\text{clk}} = \frac{\text{IC} \times \text{CPI}}{f_{\text{clk}}}, \qquad S = \frac{1}{(1 - f) + \dfrac{f}{k}}$$

Trên đường ống 5 tầng **G2**, hiệu năng thực tế chịu ảnh hưởng của ba nhóm chu kỳ: lệnh hữu ích, dừng do lệnh đa chu kỳ (`div` 33 chu kỳ, `bcd` tuần tự 28 chu kỳ) và phạt rẽ nhánh tại tầng EX (2 chu kỳ). Định luật Amdahl chỉ rõ muốn vượt qua trần tăng tốc cục bộ phải tối ưu đồng thời cả chuyển tiếp/xung đột dữ liệu lẫn phần cứng số học (`G_BCD_COMB = 1`, `G_BCD_RTC = 1`).

### 2.2. Số học phần cứng: Bù 2, Chia khôi phục (`muldiv.v`) & Double-Dabble (`bcd_unit.v`)

- **ALU 32-bit (`alu.v`):** Tổ hợp cộng/trừ bù 2, dịch logic/số học (`sll`, `sra`), so sánh có dấu `slt`/`slti` không lỗi tràn (`lt = (a[31] != b[31]) ? a[31] : diff[31]`). Vai trò thực tế của `mul`/`div`: `mul` phục vụ tính hệ số `CAL` ($1\text{ ppm} = 3\,276{,}8$ tại $G_N = 50\,000$), đổi giờ/phút/giây sang mili-giây ở `SET`; `div` tách số dư tuần/thứ ISO (`day % 7`), năm nhuận và chia khung thời gian.
- **Chia khôi phục 33 chu kỳ:** Thực hiện phép chia 32-bit **có dấu** (1 chu kỳ chốt dấu/trị tuyệt đối + 32 bước dịch--trừ--khôi phục, làm tròn về 0, dư cùng dấu số bị chia), ghi thương vào `LO` và số dư vào `HI`.
- **Double-Dabble 27 chu kỳ (`bcd_unit.v`):** Chuyển số nhị phân 27-bit (`0..99,999,999`) thành 8 chữ số thập phân BCD mà không cần phép chia liên tiếp cho 10 ở tầng phần mềm (`add3` mỗi nibble $\ge 5$ trước khi dịch trái); hỗ trợ cấu hình tổ hợp 1 chu kỳ qua tham số `G_BCD_COMB = 1`.
- **Quá giờ âm bù hai (`countdown_core.v`):** Khi đếm lùi vượt mốc `0` ở chế độ `Overtime`, thanh ghi giữ trực tiếp số nguyên có dấu 32-bit âm để firmware hiển thị `-H:MM:SS` hoặc `-S.cc`.

### 2.3. Đường ống 5 tầng G2, Forwarding, Load-Use Stall & `G_BYPASS`

- **CPU G1 (`cpu_g1.v`):** Đơn chu kỳ 2 pha (Pha B đọc BRAM lệnh/dữ liệu, Pha A chốt `PC`, thanh ghi và ghi DMEM), dùng làm lõi chuẩn đơn giản không hazard.
- **CPU G2 (`cpu_pipe.v`, `hazard.v`, `regfile.v`):**
  - **Bảo vệ `$0` hai lớp (`regfile.v`):** Khóa ghi khi `wa == 5'd0` VÀ ép đầu ra `rd1/rd2 = 32'd0`, giữ mốc nền `0` an toàn tuyệt đối cho cơ chế đánh địa chỉ MMIO `lw/sw offset($zero)`.
  - **`G_BYPASS = 1` (WB → ID Forwarding nội bộ `regfile.v`):** Vì `regfile` ghi đồng bộ ở sườn lên cuối chu kỳ, lệnh đọc ở tầng `ID` cùng chu kỳ với lệnh ghi ở tầng `WB` được mạch `byp1/byp2` nối thẳng `wd` ra `rd1/rd2`.
  - **Forwarding tại EX (`hazard.v`):** Ưu tiên tầng gần hơn (`2'b10` từ `EX/MEM` thắng `2'b01` từ `MEM/WB` để giải quyết Double Data Hazard).
  - **Load-Use Stall (`stall_lu`) & Multi-cycle Freeze (`stall_busy`):** Chèn đúng 1 bong bóng `NOP` khi lệnh ngay sau `lw` đọc thanh ghi đích; giữ nguyên `IF/ID/EX` khi `muldiv`/`bcd_unit` báo `busy = 1` và bơm `NOP` vào `EX/MEM` trong khi `MEM/WB` thoát nốt lệnh cũ.
  - **Rẽ nhánh tại EX:** Phạt 2 chu kỳ khi nhảy trúng, nhưng giảm trường hợp `lw -> beq` xuống còn 1 bong bóng nhờ so sánh ở đầu `EX`.

### 2.4. Bộ tích lũy pha phân số NCO (`timebase.v`) & Chống bóng ma LED (`seg7_scan.v`)

- **Bù trôi phân số NCO:** Tại đầu mỗi mili-giây, mạch cộng `frac + CAL` có dấu; độ dài chu kỳ 1 ms bằng `G_N + (s_q >>> 16)` (tại `G_N = 50,000`, $1\text{ LSB} \approx 0{,}0003\text{ ppm}$).
- **Chống bóng ma LED `2 µs`:** Vì transistor anode tắt chậm $T_{\mathrm{OFF}} \approx 1\,\mu\text{s}$ (`50` chu kỳ `50 MHz`), `seg7_scan.v` giữ nguyên dữ liệu đoạn của khe cũ `js = (c < G_BLANK) ? j - 1 : j` suốt `G_BLANK = 100` chu kỳ (`2 µs`) trong lúc đã tắt anode chung, triệt tiêu tỷ lệ bóng ma từ `1,242%` (tại 2 kHz) xuống `0,000%`.

---

## 3. Kiến trúc phần cứng SoC, bản đồ MMIO & tập 28 lệnh MIPS32

### 3.1. Sơ đồ khối tích hợp (`source/soc_top.v`)

```
+==============================================================================+
|                        WATCHCHIP SoC TOP (source/soc_top.v)                  |
|   clk = 50 MHz (1 miền xung nhịp duy nhất; CPU bước theo cpu_ce từ soc_regs) |
|                                                                              |
|  +-----------------------+     IMEM (8 KB, 2048w)    DMEM (4 KB, 1024w)      |
|  | MIPS32 Core           |<--- Harvard Instr Bus     <--- Data Bus           |
|  | (G1: cpu_g1.v  hoặc   |                                 |                 |
|  |  G2: cpu_pipe.v + CP0)|<==== IRQ (vector 0x180) =====+  |                 |
|  +-----------------------+                              |  v                 |
|                                               +----------------------------+ |
|                                               | Phân tán Bus MMIO (OR-Mux) | |
|                                               | 0xFFFFFF00 .. 0xFFFFFF98   | |
|                                               +----------------------------+ |
|     |             |             |               |            |          |    |
|     v             v             v               v            v          v    |
| soc_regs.v    timebase.v   buttons.v      display_ctrl.v  beeper.v   uart.v  |
| irq_ctrl.v    rtc_core.v   stopwatch.v    seg7_scan.v     PWM 2kHz  115200   |
| (8 IRQs W1C)  (DAY_SHADOW) countdown.v    (G_BLANK=100)              8N1     |
|                            alarm_ctrl.v                                      |
+==============================================================================+
```

### 3.2. Bản đồ thanh ghi MMIO (`firmware/mmio.inc`, `0xFFFFFF00..0xFFFFFF98`)

Cả hai lõi CPU giải mã trực tiếp `in_mmio = (maddr[31:8] == 24'hFFFFFF)`: mọi thanh ghi nằm ở `0xFFFFFF00..0xFFFFFF98` (offset `0x00..0x98`) và truy xuất trong **1 lệnh `lw`/`sw` duy nhất** qua bí danh offset âm `-256..-104($zero)`:

| Offset | Bí danh `$zero` | Tên thanh ghi | Quyền | Mô tả phần cứng |
| :--- | :---: | :--- | :---: | :--- |
| `0x00` | `-256` | `REG_CYCLE_COUNT` | R | Bộ đếm chu kỳ hệ thống 32-bit ở 50 MHz |
| `0x04..0x14` | `-252..-236` | `RTC_MS`, `DAY_SHADOW`, `SET_MS`, `SET_DAY`, `RTC_CTRL` | R/W | Đếm ms/ngày, chốt bóng nguyên tử lúc nửa đêm & nạp giờ 2 pha `ARM` |
| `0x18` | `-232` | `REG_CAL` | R/W | Tham số bù trôi thạch anh có dấu 32-bit cho NCO `timebase.v` |
| `0x1C..0x24` | `-228..-220` | `SW_CTRL`, `SW_VALUE`, `SW_LAP` | R/W | Điều khiển Stopwatch, giá trị ms & FIFO 8-lap phần cứng `0 ns` |
| `0x28..0x2C` | `-216..-212` | `TMR_VALUE`, `TMR_CTRL` | R/W | Giá trị đếm lùi có dấu (`Overtime`) & cờ điều khiển `countdown_core.v` |
| `0x30..0x3C` | `-208..-196` | `ALARM0`..`ALARM3` | R/W | 4 kênh báo thức độc lập + mặt nạ 7 ngày trong tuần |
| `0x40` | `-192` | `REG_BTN_EVENT` | R | Đọc sự kiện nút bấm khử rung `10 ms` từ FIFO 4 phần tử (`buttons.v`) |
| `0x44..0x4C` | `-188..-180` | `IRQ_ENABLE`, `IRQ_PENDING`, `IRQ_STAMP` | R/W | Mặt nạ 8 nguồn ngắt, cờ xóa `W1C` & tem chu kỳ ngắt (`irq_ctrl.v`) |
| `0x50..0x58` | `-176..-168` | `UART_STATUS`, `UART_RX`, `UART_TX` | R/W | UART 115200 8N1 với FIFO 64 byte và cờ lỗi khung/tràn `W1C` |
| `0x5C..0x80` | `-164..-128` | `DISP0`..`DISP7`, `BLINK_MASK`, `BRIGHT` | W | 8 ký tự LED 7 đoạn, mặt nạ nhấp nháy 2 Hz & độ sáng PWM 16 mức |
| `0x84..0x88` | `-124..-120` | `BEEP_FREQ`, `BEEP_PAT` | W | Tần số còi và mẫu giai điệu 16 khe (`64 ms/khe`) |
| `0x8C..0x90` | `-116..-112` | `CPU_CLK_DIV`, `DIV_FLAGS` | R/W | Hệ số chia `cpu_ce` ($D$) & cờ chia cho 0 |
| `0x98` | `-104` | `REG_RTC_BCD` | R/W | Đọc trực tiếp 8 chữ số BCD từ phần cứng tùy chọn `rtc_bcd.v` |

### 3.3. Tập 28 lệnh hỗ trợ (`source/control.v`, `tools/asm.py`)

- **Nhóm R-type ALU & dịch (8 lệnh):** `addu`, `subu`, `and`, `or`, `xor`, `slt`, `sll` (`nop = sll $0,$0,0`), `sra`.
- **Nhóm I-type số học, logic & hằng cao (5 lệnh):** `addiu`, `slti`, `andi`, `ori`, `lui`.
- **Nhóm đọc/ghi bộ nhớ & MMIO (2 lệnh):** `lw`, `sw`.
- **Nhóm rẽ nhánh & nhảy (5 lệnh):** `beq`, `bne`, `j`, `jal`, `jr`.
- **Nhóm nhân/chia, BCD & Coprocessor 0 (8 lệnh):** `mul` (`0x1C/0x02`), `div` (`0x00/0x1A`), `mfhi`, `mflo`, `bcd` (`opcode = 0x1C, funct = 0x10`), và `mfc0`, `mtc0`, `eret` (`opcode = 0x10`).

---

## 4. Chi tiết 5 chế độ vận hành & thuật toán ứng dụng

1. **`TIME` (`time_mode.s`):** Xoay vòng 4 màn hình con (`AM HH:MM:SS` → `HH:MM:SS.cs` → `DD.MM.YYYY` → `W## DOW`) qua phím `B`, đổi 4 chủ đề màu LED (`V_COLOR`: Đỏ → Lục → Lam → Vàng) qua phím `C`; phím `A` 1 lần tắt tiếng chuông đang kêu, nhấn nhanh 3 lần trong $\le 600\text{ ms}$ bật/tắt khóa báo thức toàn cục.
2. **`ALARM` (`alarm_mode.s`):** Quản lý 4 kênh `AL1..AL4` và chuông tròn giờ `CH`, hỗ trợ `Snooze` +5 phút bằng phím `C` khi đang reo, chỉnh thời lượng chuông (`5/10/30/60 s`) và nhịp `tick` định kỳ cho chế độ đo.
3. **`STOPWATCH` (`sw_mode.s`):** Hiển thị giờ live đủ `H:MM:SS.mmm` ở cả cấu hình `09L` (1 ms, cửa sổ trượt 9 vòng) và `99L` (10 ms, 99 vòng trong DMEM); xem lại theo mốc tuyệt đối (`SPL`) hoặc hiệu từng vòng (`GAP`) tự động tắt số `0` vô nghĩa ở đầu; mỗi lần bấm `B` khi đang chạy được `stopwatch_core.v` chụp thẳng với độ trễ `0 ns`.
4. **`TIMER` & Đồng hồ Cờ vua kép (`timer_mode.s`):**
   - Tiểu chế độ `t1`: Đếm lùi 1 đồng hồ (`H:MM:SS.mmm` khi $<10\text{ h}$, `__HH:MM:SS` khi $\ge 10\text{ h}$), chọn dừng tại `0` (`STP0`) hoặc đếm âm (`Overtime`), nhấn `A` chạy/chạy tiếp khi đang dừng, 1×`B` tạm dừng, 3×`B` $\le 600\text{ ms}$ reset an toàn, 1×`C` vừa tắt còi vừa dừng.
   - Tiểu chế độ `t2` (Chess Clock tới `99:59`): Chia 8 LED thành hai mặt `Trái | Phải`, tự đổi định dạng 3 cấp (`MM:SS` $\ge 1\text{ phút}$ → `SS.cc` $< 1\text{ phút}$ → `-S.cc` khi âm), hoán đổi một chiều `A`/`C` chỉ dùng chung **1 khối `countdown_core.v`** (0 LUT phát sinh thêm).
5. **`SET` (`set_mode.s`):** 5 trang cài đặt tương ứng 5 chế độ (`Page 0..4`), nhấp nháy `2 Hz` qua `REG_BLINK_MASK`, áp dụng công thức năm nhuận Gregorian `(y % 4 == 0 && y % 100 != 0) || (y % 400 == 0)` và tự kẹp ngày cuối tháng hợp lệ.

---

## 5. Kiến trúc firmware, ngắt CP0 & đồng bộ giờ cục bộ qua UART

Toàn bộ phần mềm nhúng gồm 12 tệp hợp ngữ trong `firmware/` chiếm **`2\,045 / 2\,048` word** IMEM (`8 KB`):

- `boot.s` khởi tạo `REG_IRQ_ENABLE`, bật `Status.IE = 1` qua `mtc0`;
- Khi nhận khung giờ chuẩn từ máy chủ cục bộ qua cổng nối tiếp UART (`$Z`, `$T...*CS\n`, `$Q/$R`), ký tự `\n` kích hoạt `irq_ctrl` dẫn CPU nhảy về vector cố định `0x0000_0180` trong `isr.s` (lưu địa chỉ trở về vào `EPC`);
- `isr.s` cất ngữ cảnh, xóa W1C bit 6 của `IRQ_PENDING`, rút byte vào vòng đệm kép và chụp tức thời `REG_RTC_MS` / `DAY_SHADOW`, sau đó quay về bằng `eret`;
- `uart_sync.s` kiểm tra checksum `*CS`, loại bỏ sai số ngoại lai $> 200\text{ ppm}$ và nạp hệ số bù `CAL` mới vào `timebase.v`.

---

## 6. Tổng kết kiểm thử 3 lớp, CPI/Amdahl, DSE Yosys & thí nghiệm E1'–E4'

| Hạng mục kiểm chứng | Công cụ / Nguồn | Kết quả đo thực tế |
| :--- | :--- | :--- |
| **Kiểm thử đơn vị & bus (28 bài)** | `run_unit.sh all` | **100% PASS** (`alu`: 4\,200, `muldiv`: 5\,806, `bcd`: 112\,537, `control`: 82\,646, `hazard`: 200\,007, `seg7`: 25\,362...) |
| **Đồng mô phỏng 3 bên & Đột biến** | `cosim_iss.py`, `cosim_mars.py`, ModelSim | `cosim_iss 25` (cả 6 kịch bản SoC), `cosim_mars 19`, 9/9 bài hazard khớp ModelSim, bắt 3/3 đột biến ngắt |
| **Toàn hệ thống 5 chế độ** | `testbench/hdl/system_tb.v` | **PASS `system_tb 663`** (cả lõi G1 và G2, 2\,045/2\,048 word IMEM) |
| **Hiệu năng G1 vs G2 (CPI/Amdahl)** | `testbench/benchmarks/cpi.py` | Mốc cơ sở 634 (`cpi_benchmark.json`): G1 `CPI = 1,497` (`16,70 MIPS`), G2 `CPI = 2,118` (`23,61 MIPS`, `+41,4%`); bản 663: G1 `1,536`, G2 `2,151` (`+42,8%`) |
| **Tổng hợp DSE (Yosys 0.66)** | `dse_report.py` (`synth_xilinx`) | SoC G1: `3\,741 LUT` / `2\,734 FF`; SoC G2: `3\,632 LUT` / `3\,192 FF`; `G_BCD_COMB=1` giảm `fmt.s` `162→135` cyc (`-16,7%`, riêng lệnh `bcd` `28→1`, `+237 LUT`); `G_BCD_RTC=1` giảm `224→24` cyc (`-89,3%`, tải `73,2%` @ 32,77 kHz, `+60 LUT`) |
| **Thí nghiệm E1'–E4'** | `exp_cal_tb.v`, `exp_e3_tb.v`, `exp_e4_tb.v` | **E1'–E2':** bù trôi còn $\le 0{,}10\text{ ppm}$, khớp 0 cyc lệch; **E3:** Capture `0 ns` trên `360/360` lần bấm (so với TB `768,5 µs` polling); **E4':** `0,000%` bóng ma với `G_BLANK = 100` (`2 µs`) |

> **Giới hạn đánh giá trung thực:** Toàn bộ thiết kế được kiểm chứng ở mức mô phỏng hành vi RTL (`Icarus Verilog`, `ModelSim`, `Python ISS`, `MARS 4.5`) và tổng hợp ước lượng phần tử Xilinx 7-Series qua `Yosys 0.66`; chưa nạp trên bo mạch FPGA vật lý nên không công bố $F_{\max}$ sau Place-and-Route.

---

## 7. Phân công nhiệm vụ & bản đồ đóng góp (`TV1`–`TV5`)

| Mã TV | Mảng phụ trách chính | Thành phần phần cứng, công cụ & tài liệu |
| :---: | :--- | :--- |
| **`TV1`** | Tổng quan, Lý thuyết & CPU G1 | Hệ sinh thái công cụ, lõi đơn chu kỳ 2 pha (`source/cpu_g1.v`), Chương 1–2 & §3.1–§3.3 báo cáo |
| **`TV2`** | Nhóm trưởng — Kiểm thử, Hiệu năng, DSE & Báo cáo | Trình dịch `asm.py`, `iss.py`, `cosim_*`, `system_tb.v` (`663` assertions), gói `testbench/benchmarks/`, Chương 5–6 & tổng hợp báo cáo |
| **`TV3`** | CPU G2, Hazard, CP0, Control & RegFile | Đường ống 5 tầng (`cpu_pipe.v`), `hazard.v`, `control.v`, `regfile.v`, bộ đồng xử lý CP0 & đối chiếu chéo ModelSim |
| **`TV4`** | Khối Số học & Hệ ngoại vi RTL | `alu.v`, `muldiv.v`, `bcd_unit.v`, `timebase.v`, `rtc_*`, `buttons.v`, `stopwatch_core.v`, `countdown_core.v`, `alarm_controller.v`, `display_ctrl.v`, `seg7_scan.v`, `beeper.v`, `uart.v`, `irq_ctrl.v`, `soc_regs.v` |
| **`TV5`** | Tích hợp SoC, Firmware & Sản phẩm RTL | `soc_top.v`, bản đồ MMIO `mmio.inc`, firmware 5 chế độ `firmware/*.s` (`2\,045` word), `seg7_codec.py`, `WatchChip.exe`, `clock_terminal.py` & `README.md`/`OVERVIEW.md` |
