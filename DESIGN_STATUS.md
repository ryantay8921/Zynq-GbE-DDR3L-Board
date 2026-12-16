# Zynq-7010 Board: Design Status

**Read this first.** Any session (human or AI) working on this board starts here, then checks the
actual .kicad_sch files before trusting anything below. Update this file after every verified change
and commit it with the schematic.

Last verified against the files: 2026-12-15 (zynq_ps_mio save 21:17 PT)
Reference design: ZettBrett Reloaded Rev B (Phil's Lab). Course: Fedevel Advanced Digital Hardware Design.
Fab/assembly: JLCPCB with LCSC parts. Design guide doc: claude.ai artifact "Zynq GbE + DDR3L Board: Design Guide".

---

## 0. Project goal (everything is judged against this)

An Ethernet test platform for fintech: receive NASDAQ ITCH market data and measure tick-to-trade latency in hardware.
- **Core path:** 2nd Ethernet PHY (RTL8211F) wired to the PL (bank 35, 2.5V RGMII). Packets go PHY -> FPGA fabric -> PHY with no CPU.
  PL blocks: MAC + UDP, ITCH/MoldUDP64 parser, order book, strategy, pre-trade risk, order TX, hardware timestamps.
- **Support path:** PS Ethernet (PHY #1, MIO16-27) for Linux, configuration, dashboards, and a software-latency baseline to compare against.
- **Board basics that serve it:** DDR3L (buffers, Linux), QSPI boot, microSD (Linux rootfs, ITCH files, latency logs), FT2232H (program/debug over USB-C).
- Exchange simulator + reference order book run on a PC.
- Example/reference board: ZettBrett. We follow it where it fits the goal, not as a requirement.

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
| Boot | QSPI (MIO5 pull-up populated, pull-down DNP). Verified straps = 100 (QSPI) | JTAG boot = swap MIO5 resistor. microSD does NOT change this: BootROM can only SD-boot from SD0 on MIO40-45; our SD is SD1 on MIO10-15. Flow: BootROM -> QSPI BOOT.BIN (FSBL + bitstream + U-Boot) -> U-Boot loads kernel/devicetree/rootfs from SD1 |
| JTAG/UART | **FT2232H on board** (ch A JTAG, ch B UART1) + 6-pin JTAG header backup | Program/debug over the single USB-C. Configure once with Vivado `program_ftdi` |
| PS_POR_B | SN74LVC1G07 open-drain driven by PG_3V3, 4.7k pull-up to 3V3 | Not from FTDI (ZettBrett used FTDI ADBUS5) |
| Storage | **microSD (TF-015, C113206) on SD1 MIO10-15, card detect MIO0** (bank 500, 3.3V). LOCKED 12/15 by Ryan | Linux root filesystem + capture storage. Matches Vivado PS7 config |
| USB OTG | **NOT on this revision** (decided 12/15). MIO28-39 no-connect. | - |
| Ethernet | **Two PHYs, LOCKED 12/15 by Ryan.** PHY #1 on PS (MIO16-27, 1.8V RGMII): Linux, config, dashboard, software-latency baseline. PHY #2 on PL bank 35 (2.5V RGMII): the trading pipeline | PS Ethernet is hard-wired to the ARM and cannot feed FPGA logic. RXC of PHY #2 on an MRCC/SRCC pin |
| Annotation | Reset + sheet x100. Zynq units must share ONE reference | Otherwise PCB gets 5 Zynqs |

## 2. Sheet status

| Sheet | File | Status |
|---|---|---|
| Power_Input | power_input.kicad_sch | **Verified 12/15.** See section 3 |
| Zynq_power_decoupling | zynq_power_decoupling.kicad_sch | **Verified 12/06.** Matches UG933 CLG400 Z-7010 tables rail by rail. MIO0_500 on 3V3 |
| Zynq_config | zynq_config.kicad_sch | **Verified 12/15.** JTAG header, ESD, pull-ups, DONE LED, PROGRAM button, boot straps (3.3V bank 500), USBLC6 on D_P/D_N |
| USB_Uart_Jtag | uart_jtag.kicad_sch | **Verified 12/15 16:40.** FT2232HL (U401): VREGIN on +3V3, VREGOUT+VCORE on private net 1V8_FTDI, VPLL/VPHY via 120R ferrites, VCCIO 3V3, RESET# 100k/100k from +5V, REF 12k, 12 MHz crystal + 2x33pF, 93LC56 EEPROM (12k pull-ups CS/CLK/DO, 2k49 DO-DI), JTAG ADBUS0-3 = TCK/TDI/TDO/TMS via 22R, UART BDBUS0 to MIO9 (B5) and BDBUS1 to MIO8 via 22R |
| Zynq_PS_MIO | zynq_ps_mio.kicad_sch | **Verified 12/15 21:17.** U3302 W25Q128JVSIQ QSPI (CS MIO1, DI pin5 MIO2, DO pin2 MIO3, IO2 MIO4, IO3 MIO5, CLK MIO6 via R3307 22R, C3307 100nF). U3303 33.333 MHz osc -> R3301 22R -> PS_CLK E7, C3301. POR: U3304 SN74LVC1G07 A=PG_3V3, Y=PS_POR_B C7, R3320 4.7k to 3V3, C3302. SRST B10: R3318 12k to 1V8, C3305 100nF, SW3301 to GND. VREF E11: R3322/R3323 12k/12k from 1V8, C3304. LED MIO7 -> R3321 1k -> D3301. User button MIO42 (E12): R3310 10k to 1V8, SW3302 to GND. microSD Card3301 TF-015 on SD1 MIO10-15 (6x 10k to 3V3, CLK via R3306 22R), CD on MIO0, C3308 10uF + C3306 100nF, VSS + shell GND. ENET0 TX via 22R (R3302-05, R3324-25) + RX/MDC/MDIO/RST(MIO40)/INT(MIO41) labels. All parts 0402 or listed footprints, all have LCSC field |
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
- [ ] Connectors sheet: header must use the exact label names of MIO43-51: A9 F13 B15 D16 B14 B12 C12 B13 B9 (1.8V I/O). MIO28-39 labels (C16 C13 C15 E16 A14 D15 A12 F12 A11 A10 E13 C18) go nowhere: ERC single-label warnings are expected.
- [ ] ETH_* labels on PS_MIO are single until gb_eth (PHY #1) sheet is built: PHY side needs RX 22R, MDIO 1.5k pull-up, ETH_INT_N pull-up, reset buffer (SN74LVC1G07 1V8 in, open-drain).
- [ ] U203 LS1205EVD33 has no LCSC number (buy from DigiKey, hand-place or consign).
- [ ] New easyeda2kicad imports put their number in `LCSC Part`. Add an `LCSC` field when placing (or ask Claude to copy them). Done for power_input, uart_jtag, zynq_config, zynq_ps_mio.
- [ ] easyeda2kicad footprint lib lives in Documents\Kicad\easyeda2kicad (not in git). Move used footprints into RT_Lib eventually.
- [ ] Optional: delete C3148 (extra 100uF on VCCO_0, Bank 0 already has 47uF).

## 5. Session log

- 12/15: Committed baseline. Boot straps moved to 3.3V (MIO7 pull-down). JTAG header nets labeled JTAG_TCK/TDI/TDO/TMS. J201 shield pin S1 -> SH. easyeda2kicad footprint library registered.
  FT2232H sheet wired and verified (U401 FT2232HL, U402 93LC56, X401 12 MHz, 33pF C1562). Created DESIGN_STATUS.md, tools/netcheck.py,
  and the zynq-board-verify skill. Copied `LCSC Part` -> `LCSC` on 28 parts (power_input 14, uart_jtag 6, zynq_config 8); netlist confirmed identical before/after.
  Decided: FT2232H on board (program over USB-C).
- 12/15 evening: PS_MIO sheet wired and verified. USB OTG dropped from this revision. Label rename PS_MIO0_50x -> PS_MIOx_500 (x = MIO number, 500 = bank) on
  zynq_ps_mio, zynq_config, uart_jtag, netlist identical (backup tools/backup_rename). Copied LCSC Part -> LCSC on 6 PS_MIO parts (U3302, U3303, U3304, Card3301, SW3301, SW3302), netlist identical.
  Label convention: PS_MIOx_500 = MIO number x in bank 500. Other PS_MIO labels are Zynq ball names (B10 = PS_SRST_B, C7 = PS_POR_B, E7 = PS_CLK, E11 = VREF, E12 = MIO42 button).
  Next: connectors sheet (header for MIO43-51), then gb_eth PHY #1, DDR, PHY #2 on PL.

### Vivado PS7 MIO map (from ps7_summary.html, authoritative)
MIO0 SD1 CD | MIO1-6 QSPI (CS, IO0-3, CLK) | MIO7 GPIO LED | MIO8 UART1 TX | MIO9 UART1 RX | MIO10-15 SD1 (D0, CMD, CLK, D1, D2, D3) |
MIO16-27 ENET0 RGMII | MIO28-39 unused (no USB OTG this rev) | MIO40 ENET reset | MIO41-51 GPIO (41 PHY INT, 42 user button, 43-51 header) | MIO52 MDC, MIO53 MDIO.
Bank 500 LVCMOS 3.3V, bank 501 LVCMOS 1.8V.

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
- 12/15 PS_MIO_VREF: earlier plan said leave floating. Wrong: UG865 says tie to 1/2 VCCO_MIO1 when RGMII is on MIO. Now 12k/12k divider from 1V8.
- 12/15 PS_MIO: SD card detect was labeled E7 (PS_CLK net) -> moved to PS_MIO0_500. QSPI IO0/IO1 were swapped -> DI pin5 = MIO2, DO pin2 = MIO3. Flash CLK 22R and VCC 100nF added. SRST button pins 3/4 were on a 12k+100nF node instead of GND, C3305 floating -> fixed. microSD VSS/shell were unconnected, VDD caps missing -> fixed.
- 12/15 FTDI sheet: VREGIN unconnected, VCORE on global +1V8 (would short FTDI regulator to board buck), EEPROM VCC/C407 and pull-ups floating, JTAG ADBUS mapping scrambled. All fixed. RESET divider moved from VCC (pre-eFuse) to +5V.


## 7. How to verify (tools/netcheck.py)

`tools/netcheck.py` parses the .kicad_sch files directly and builds the netlist (pins, wires, labels, power symbols).
Run from the project folder: `python tools/netcheck.py *.kicad_sch` -> writes tools/nets.json. Still run KiCad ERC; the script checks connectivity, not rules.

Rule for Claude: NEVER write to any .kicad_sch/.kicad_pro while KiCad is open (~*.lck files present). Check for lock files first; if present, ask Ryan to close KiCad and wait.
Habits: commit to git after every session; re-verify after any library swap, re-annotation or restore.

## 8. Handoff: how to work with Ryan (read before replying)

- Read this file, then run tools/netcheck.py on the sheets involved and check the actual files before saying anything about their state.
- Never write to .kicad_sch/.kicad_pro while ~*.lck files exist. Ask him to close KiCad first. Never tell him to "close without saving".
- Wiring: schematic-style drawings (parts placed at the pins they connect to). No text pin lists, no net-by-net tables, no arrows that point the wrong way.
- Put every step in the reply. Do not point him to this file, a README or earlier messages. He will not scroll up.
- Explain part pin behavior (e.g. SKRPANE010: pins 1+2 one contact, 3+4 the other) and what label names mean.
- Parts lists: one complete table with exact search names from his libs (!RT_ catalog first, easyeda2kicad second), value, qty, LCSC, connections.
- Use MIO numbers AND his label names together (e.g. "MIO2, label PS_MIO2_500, ball B8").
- Do not flip-flop on locked decisions (section 1). Never suggest dropping the microSD.
- Concise, direct, no em-dashes.

## 9. Plan for the remaining sheets (in order)

1. **Fix Zynq references:** set U3101/U3201/U3301/U3401/U3501 to one reference. KiCad closed, then edit, then re-run netcheck.
2. **Connectors sheet:** 2x? header with MIO43-51 labels (A9 F13 B15 D16 B14 B12 C12 B13 B9) at 1.8V, plus bank 34 3.3V Pmod-style header(s), GND and 3V3/1V8 pins. Second RJ45 for PHY #2 lives on its own sheet.
3. **gb_eth (PHY #1, PS):** RTL8211F, VDDIO 1.8V (matches bank 501). TX already has 22R on PS_MIO sheet; add RX 22R near PHY, MDIO 1.5k pull-up to 1V8, ETH_INT_N pull-up, PHY reset from ETH_RST_N_1V8 (MIO40) through SN74LVC1G07 (open-drain, pull-up to PHY reset domain), 25 MHz crystal, strap resistors, RJ45 with magnetics, center taps per datasheet.
4. **Zynq_DDR3 + ddr3_module:** 2x MT41K256M16 (32-bit), VRN 100R to 1V35, VRP 100R to GND, DDR_VREF to VREF pins, VTT +0V675 to terminations (never join DDR_VREF and +0V675), fly-by address/command.
5. **PHY #2 on PL (bank 35, 2.5V RGMII):** second RTL8211F with VDDIO 2.5V, RXC on an MRCC/SRCC pin, own RJ45. This is the trading pipeline port.
6. **Zynq_PL:** PL clock, bank 34 header nets, bank 35 PHY #2 nets.
7. ERC, footprint assignment check, then layout.

Design guide doc (claude.ai artifact): a890e836-dffe-43ef-ba9e-53f4efdd4a69 (tabs: Parts, KiCad structure, Sheet-by-sheet parts, Use cases incl. FPGA trading pipeline).
Reference PDF: ZettBrett Reloaded Rev B schematic.
