# Zynq-7010 Board: Design Status

**Read this first.** Any session (human or AI) working on this board starts here, then checks the
actual .kicad_sch files before trusting anything below. Update this file after every verified change
and commit it with the schematic.

Last verified against the files: 2026-12-15 (uart_jtag save 16:40 PT)
Reference design: ZettBrett Reloaded Rev B (Phil's Lab). Course: Fedevel Advanced Digital Hardware Design.
Fab/assembly: JLCPCB with LCSC parts. Design guide doc: claude.ai artifact "Zynq GbE + DDR3L Board: Design Guide".

---

## 1. Locked design decisions (do not change without updating this file)

| Decision | Value | Why |
|---|---|---|
| FPGA | XC7Z010-1CLG400C (LCSC C2843417) | Course target, ZettBrett match |
| Power input | Single USB-C (J201), power + data | One cable for power, JTAG, UART |
| Input protection | SMAJ5.0A TVS (cathode on VBUS) + LS1205EVD33 eFuse | LS1205 bought from DigiKey (LCSC stock ~1) |
| Rail sequence | 1V0 -> 1V8 -> 1V35 -> 3V3 via PG->EN chain | Xilinx power-on order |
| Bank 500 (MIO0-15) | **3.3V** | QSPI flash, UART, straps, PS_CLK all 3.3V. Matches Vivado PS7 config |
| Bank 501 (MIO16-53) | **1.8V LVCMOS** | RGMII Ethernet (RTL8211F strapped 1.8V I/O) |
| Bank 502 (DDR) | 1.35V DDR3L | 2x MT41K256M16, 32-bit, 1066 MT/s, 50 ohm system |
| Bank 34 | 3.3V | Expansion header (Pmod style) |
| Bank 35 | 2.5V (hard-wired, no 0 ohm select) | LVDS for future ADC + 2nd Ethernet PHY (trading pipeline) |
| Bank 0 | 3.3V, CFGBVS high | Config/JTAG |
| Bank 13 | VCCO_13 tied to 3V3, no caps | Not bonded on 7Z010 (ZettBrett does the same) |
| Boot | QSPI (MIO5 pull-up populated, pull-down DNP) | JTAG boot = swap MIO5 resistor |
| JTAG/UART | **FT2232H on board** (ch A JTAG, ch B UART1) + 6-pin JTAG header backup | Program/debug over the single USB-C. Configure once with Vivado `program_ftdi` |
| PS_POR_B | SN74LVC1G07 open-drain driven by PG_3V3, 4.7k pull-up to 3V3 | Not from FTDI (ZettBrett used FTDI ADBUS5) |
| Storage | microSD on SD1 MIO10-15 (bank 500, 3.3V) - **pending confirmation** | SD cards need 3.3V signaling; bank 501 is 1.8V |
| USB OTG | USB3320C ULPI on MIO28-39 (ZettBrett copy) - **planned, after PS_MIO** | Host port: RTL-SDR dongle, webcam, storage |
| 2nd Ethernet PHY | RTL8211F on PL bank 35, 2.5V RGMII - **planned** | FPGA trading pipeline demo. RXC on an MRCC/SRCC pin |
| Annotation | Reset + sheet x100. Zynq units must share ONE reference | Otherwise PCB gets 5 Zynqs |

## 2. Sheet status

| Sheet | File | Status |
|---|---|---|
| Power_Input | power_input.kicad_sch | **Verified 12/15.** See section 3 |
| Zynq_power_decoupling | zynq_power_decoupling.kicad_sch | **Verified 12/06.** Matches UG933 CLG400 Z-7010 tables rail by rail. MIO0_500 on 3V3 |
| Zynq_config | zynq_config.kicad_sch | **Verified 12/15.** JTAG header, ESD, pull-ups, DONE LED, PROGRAM button, boot straps (3.3V bank 500), USBLC6 on D_P/D_N |
| USB_Uart_Jtag | uart_jtag.kicad_sch | **Verified 12/15 16:40.** FT2232HL (U401): VREGIN on +3V3, VREGOUT+VCORE on private net 1V8_FTDI, VPLL/VPHY via 120R ferrites, VCCIO 3V3, RESET# 100k/100k from +5V, REF 12k, 12 MHz crystal + 2x33pF, 93LC56 EEPROM (12k pull-ups CS/CLK/DO, 2k49 DO-DI), JTAG ADBUS0-3 = TCK/TDI/TDO/TMS via 22R, UART BDBUS0 to MIO9 (B5) and BDBUS1 to MIO8 via 22R |
| Zynq_PS_MIO | zynq_ps_mio.kicad_sch | Started: MIO0-8 labels only. Next: QSPI, PS_CLK, PS_POR_B, PS_SRST_B, UART MIO8/9 |
| Zynq_DDR3 | zynq_ddr3.kicad_sch | Not started (unit placed). Needs VRN 100R to 1V35, VRP 100R to GND |
| Zynq_PL | zynq_pl.kicad_sch | Not started (unit placed) |
| DDR3L_memory | ddr3_module.kicad_sch | Empty |
| gb_eth | gb_eth.kicad_sch | Empty |
| Connectors | connectors.kicad_sch | Empty |

## 3. Verified power values (power_input.kicad_sch)

Vout = 0.6 x (1 + Rtop/100k), SY8003ADFC (C178236), inductor FNR4030S2R2MT 2.2uH 3.2A (C167869) on all four.

| Rail | Rtop | Vout |
|---|---|---|
| +1V | 68k (C36871) | 1.008 V |
| +1V8 | 200k (C25764) | 1.800 V |
| +1V35 | 124k (C36777) | 1.344 V |
| +3V3 | 453k (C170322) | 3.318 V |

PG nodes: 12k up to 5V, 100nF + 100k down, 10k into next EN. TPS51200 (C34771): VIN 3V3, REFIN 10k/10k from 1V35,
REFOUT = DDR_VREF, VO = +0V675 (VTT), PGOOD own net with 100k pull-up, EN on 3V3. TLV75525 (C544744): IN 3V3, EN 3V3.
DDR_VREF (quiet reference) and +0V675 (VTT power) are separate nets, never connect them.

## 4. Open issues (fix before layout)

- [ ] **Zynq units still have 5 references** (U3101/U3201/U3301/U3401/U3501). Set all to one ref (e.g. U301), then annotate with Regroup unchecked.
- [ ] U203 LS1205EVD33 has no LCSC number (buy from DigiKey, hand-place or consign).
- [ ] New easyeda2kicad imports put their number in `LCSC Part`. Add an `LCSC` field when placing (or ask Claude to copy them).
- [ ] easyeda2kicad footprint lib lives in Documents\Kicad\easyeda2kicad (not in git). Move used footprints into RT_Lib eventually.
- [ ] Optional: delete C3148 (extra 100uF on VCCO_0, Bank 0 already has 47uF).
- [ ] Confirm decisions: microSD on MIO10-15, USB OTG sheet.

## 5. Session log

- 12/15: Committed baseline. Boot straps moved to 3.3V (MIO7 pull-down). JTAG header nets labeled JTAG_TCK/TDI/TDO/TMS. J201 shield pin S1 -> SH. easyeda2kicad footprint library registered.
  FT2232H sheet wired and verified (U401 FT2232HL, U402 93LC56, X401 12 MHz, 33pF C1562). Created DESIGN_STATUS.md, tools/netcheck.py,
  and the zynq-board-verify skill. Copied `LCSC Part` -> `LCSC` on 28 parts (power_input 14, uart_jtag 6, zynq_config 8); netlist confirmed identical before/after.
  Decided: FT2232H on board (program over USB-C), USB OTG (USB3320C) planned after PS_MIO.

## 6. Fixed issues log (so they don't come back)

- 12/06 TVS D201 was reversed (cathode on GND). Fixed.
- 12/06 1V0 buck missing 68k top resistor (lost during library swap ~11/22-26). Fixed.
- 12/06 VCCO_MIO0_500 was on 1V8. Moved to 3V3.
- 12/06 USB-C VBUS pins A9/B4/B9 unconnected. Fixed.
- 12/06 TPS51200 PGOOD shorted to GND via junction on C228 wire; then C235 landed on PGOOD. Both fixed.
- 12/06 Buck inductors were 0402 10mA parts. Replaced with FNR4030S2R2MT.
- 12/06 R206/R218/R220 were THT axial footprints. Replaced with 0402 1%.
- 12/15 1V8 divider had 124k instead of 200k after re-annotation. Fixed.
- 12/15 Boot straps moved from 1V8 to 3V3, MIO7 changed to pull-down.
- 12/15 J201 shield pin S1 renamed SH to match HRO footprint.
- 12/15 easyeda2kicad footprint library registered in KiCad.
- 12/15 FTDI sheet: VREGIN unconnected, VCORE on global +1V8 (would short FTDI regulator to board buck), EEPROM VCC/C407 and pull-ups floating, JTAG ADBUS mapping scrambled. All fixed. RESET divider moved from VCC (pre-eFuse) to +5V.

 (tools/netcheck.py)

## 7. How to verify (tools/netcheck.py)

`tools/netcheck.py` parses the .kicad_sch files directly and builds the netlist (pins, wires, labels, power symbols).
Run from the project folder: `python tools/netcheck.py *.kicad_sch` -> writes tools/nets.json. Still run KiCad ERC; the script checks connectivity, not rules.

Habits: commit to git after every session; re-verify after any library swap, re-annotation or restore.
