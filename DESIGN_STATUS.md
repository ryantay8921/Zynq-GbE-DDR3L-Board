# Zynq-7010 Board: Design Status

**Read this first.** Any session (human or AI) working on this board starts here, then checks the
actual .kicad_sch files before trusting anything below. Update this file after every verified change
and commit it with the schematic.

Last verified against the files: 2026-12-22 (gb_eth, KiCad netlist + ERC after R601 junction)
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
| Zynq_config | zynq_config.kicad_sch | **Verified 12/15.** JTAG header, ESD, pull-ups, DONE LED, PROGRAM button, boot straps (3.3V bank 500), USBLC6 (D3202 after 12/17 re-annotation, DONE LED is D3201) on D_P/D_N. Refs re-checked 12/18, connectivity identical |
| USB_Uart_Jtag | uart_jtag.kicad_sch | **Verified 12/15, refs re-checked 12/18 (re-annotated, connectivity identical).** FT2232HL (U402): VREGIN on +3V3, VREGOUT+VCORE on private net 1V8_FTDI, VPLL/VPHY via 120R ferrites FB401/FB402, VCCIO 3V3, RESET# 100k/100k (R405/R406) from +5V, REF 12k (R407), 12 MHz crystal X401 + 2x33pF, 93LC56 EEPROM (U401, 12k pull-ups R401/R403/R404, 2k49 R402 DO-DI), JTAG ADBUS0-3 = TCK/TDI/TDO/TMS via 22R R410-R413, UART BDBUS0 to MIO9 (B5) via R408 and BDBUS1 to MIO8 via R409 |
| Zynq_PS_MIO | zynq_ps_mio.kicad_sch | **Verified 12/15, refs re-checked 12/18 (re-annotated, connectivity identical).** U3302 W25Q128JVSIQ QSPI (CS MIO1, DI pin5 MIO2, DO pin2 MIO3, IO2 MIO4, IO3 MIO5, CLK MIO6 via R3307 22R, C3301 100nF). U3303 33.333 MHz osc -> R3313 22R -> PS_CLK E7, C3302. POR: U3304 SN74LVC1G07 A=PG_3V3, Y=PS_POR_B C7, R3321 4.7k to 3V3, C3308, C3305 VCC cap. SRST B10: R3320 12k to 1V8, C3306 100nF, SW3302 to GND. VREF E11: R3318/R3319 12k/12k from 1V8, C3307. LED MIO7 -> R3316 1k -> D3301. User button MIO42 (E12): R3317 10k to 1V8, SW3301 to GND. microSD Card3301 TF-015 on SD1 MIO10-15 (6x 10k R3308/09/10/12/14/15 to 3V3, CLK via R3311 22R), CD on MIO0, C3303 10uF + C3304 100nF, VSS + shell GND. ENET0 TX via 22R R3301-R3306 in MIO order (MIO16 TXCLK, 17 TXD0, 18 TXD1, 19 TXD2, 20 TXD3, 21 TXCTL) + RX/MDC/MDIO/RST(MIO40)/INT(MIO41) labels. All parts 0402 or listed footprints, all have LCSC field |
| Zynq_DDR3 | zynq_ddr3.kicad_sch | **Verified 12/17.** U3401 bank 502: 73 global labels (DDR_DQ0-31, DDR_DM0-3, DDR_DQS0-3_P/_N, DDR_A0-14, DDR_BA0-2, DDR_CK_P/N, DDR_CK_E, DDR_CS_N, DDR_RAS_N, DDR_CAS_N, DDR_WE_N, DDR_ODT, DDR_RST_N, DDR_VRN, DDR_VRP). 24x 49.9R to +0V675 (R3401-R3424), R3425 100R across CK, R3426 VRN 100R to +1V35, R3427 VRP 100R to GND, R3428 DDR_RST_N 4.7k to GND, VTT caps 4x47n+4x470n+4x4.7u (C3401-C3412) |
| Zynq_PL | zynq_pl.kicad_sch | Not started (unit placed) |
| DDR3L_memory | ddr3_module.kicad_sch | **Verified 12/17.** U501 (lanes 0-1, DDR_DQ0-15) and U502 (lanes 2-3, DDR_DQ16-31) MT41K256M16TW-107:P C253882, 2-unit symbol (A signals, B power) in easyeda2kicad lib. ZQ 240R to GND (R501, R502). VREFCA/VREFDQ to DDR_VREF with 47nF each (4). +1V35: 32x47nF, 4x470nF, 4x4.7uF. Address/command shared, VTT termination on Zynq_DDR3. NC balls J1 J9 L1 L9 M7 left open, no NC flags (pins typed no_connect) |
| gb_eth | gb_eth.kicad_sch | **Verified 2026-12-22** (KiCad hierarchical netlist + ERC, 0 errors on sheet). PHY #1 on ENET0: U602 RTL8211F-CG (C187932). I/O 1.8V from PHY internal LDO (CFG_EXT=0 via R617, CFG_LDO=10 via R618 high / R619 low), DVDD_RG pin 28 = ETH1_VDDIO with C614 1uF + C615/C616. AVDD33 via FB601 120R + C604-C606. REG_OUT pin 30 via L601 FNR4030S2R2MT 2.2uH (C167869) to ETH1_VCORE (C607 10uF + C608-C612). DVDD33 pin 29 on +3V3 (C602/C603). X601 X322525MOB4SI 25 MHz (C9006) + C613/C617 15pF. R616 RC0402FR-072K49L RSET 2.49k (C145071). CLKOUT pin 35 NC. RX: PHY RXC/RXD0-3/RXCTL -> R602-R607 22R -> ETH_RXCLK/RXD0-3/RXCTL (MIO22-27, B17 D11 A16 F15 A15 D13). TX labels from R3301-R3306 on Zynq_PS_MIO to pins 20,18,17,16,15,19. Straps: R608 RXDLY + R609 TXDLY + R611 PHYAD0 4.7k to ETH1_VDDIO; R612 PHYAD1, R613 PHYAD2, R622 PLLOFF 1k to GND (no R610) -> PHY address 1, PLL on, both RGMII delays in PHY (Linux phy-mode = "rgmii-id"). MDC MIO52 C10, MDIO MIO53 C11 with R614 1.5k to +1V8. ETH_INT_N MIO41 C17 with R615 4.7k to +1V8. Reset: ETH_RST_N_1V8 (MIO40, D14) -> U601 SN74LVC1G07 pin 2 A (VCC +1V8, C601) -> pin 4 Y open drain -> phyrstb -> U602 pin 12, R601 4.7k to +3V3. RJ601 HR911130A (C54408): MDI0-3 pairs to PHY pins 1/2, 4/5, 6/7, 9/10; P1 CT via C618 100nF to GND; P10 BS_CAP, shields, YEL_K to GND; GRN_A +3V3 / GRN_K via R620 510R to LED2 pin 34; YEL_A via R621 510R to LED1 pin 33. All parts have LCSC |
| Connectors | connectors.kicad_sch | **Verified 12/21** (KiCad netlist + ERC, 0 mismatches vs section 10). H701 J_MIO A2541WV-2X6P (1-9 = A9 F13 B15 D16 B14 B12 C12 B13 B9, 10 +1V8 + C702 100nF, 11/12 GND). U701 Pmod JA + U703 Pmod JB PM254-2-06-W-8.5: pins 1-4,7-10 on JAn_C/JBn_C, each with CG0402MLU-3.3G ESD to GND (R726-R733, R702/R703/R708-R713) and 200R to global JAn/JBn (R701,R704-R707,R737-R739; R714-R721); 5/11 GND; 6/12 JA_3v3/JB_3v3 via PTC U705/U702 + C701/C703, C705/C704. J703 J_EXP: pin n = EXP_n (1-26), 27/28 EXP_3v3 via PTC U707 + C718/C719, 29-32 GND. J704 J_LVDS QSH-030: LVDS0-16_P/N, SDR_* (28 = SDR_TXNRX), +5V 32-38, +3V3 40-46, +2V5 48/50, GND 14,30,52-64; C720-C725 10uF+100nF per rail. All 53 parts have LCSC. Global labels JA*/JB*/EXP_*/LVDS*/SDR_* end on Zynq_PL (not drawn yet, single-label ERC expected) |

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

- [ ] **Zynq units still have 5 references** (still true 12/18: U3101 unit 4 power, U3201 unit 5 config, U3301 unit 2 PS_MIO, U3401 unit 3 DDR, U3501 unit 1 PL). Set all to U301 in Symbol Properties (units already distinct). Afterwards annotate only with Keep existing annotations.
- [ ] Connectors sheet: header must use the exact label names of MIO43-51: A9 F13 B15 D16 B14 B12 C12 B13 B9 (1.8V I/O). MIO28-39 labels (C16 C13 C15 E16 A14 D15 A12 F12 A11 A10 E13 C18) go nowhere: ERC single-label warnings are expected.
- [ ] U203 LS1205EVD33 has no LCSC number (buy from DigiKey, hand-place or consign).
- [ ] New easyeda2kicad imports put their number in `LCSC Part`. Add an `LCSC` field when placing (or ask Claude to copy them). Done for power_input, uart_jtag, zynq_config, zynq_ps_mio.
- [ ] easyeda2kicad footprint lib lives in Documents\Kicad\easyeda2kicad (not in git). Move used footprints into RT_Lib eventually.
- [ ] Optional cleanup: U601, L601, R616 on gb_eth show ERC lib_symbol_mismatch (placed copies older than the redrawn easyeda2kicad library). Tools > Update Symbols from Library on those three.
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

- 12/17: DDR3 sheets done (Ryan). I/O allocation plan for banks 34/35 approved (section 10). Capabilities: Ethernet/fintech core, SDR via LVDS expansion, robot via bank 34.

### Vivado PS7 MIO map (from ps7_summary.html, authoritative)
MIO0 SD1 CD | MIO1-6 QSPI (CS, IO0-3, CLK) | MIO7 GPIO LED | MIO8 UART1 TX | MIO9 UART1 RX | MIO10-15 SD1 (D0, CMD, CLK, D1, D2, D3) |
MIO16-27 ENET0 RGMII | MIO28-39 unused (no USB OTG this rev) | MIO40 ENET reset | MIO41-51 GPIO (41 PHY INT, 42 user button, 43-51 header) | MIO52 MDC, MIO53 MDIO.
Bank 500 LVCMOS 3.3V, bank 501 LVCMOS 1.8V.

- 12/17-18: Ryan finished DDR3 (Zynq_DDR3 + DDR3L_memory, verified 12/17) and re-annotated. 12/18 check: netcheck on all sheets, connectivity identical to 12/15 on power_input, uart_jtag, zynq_config, zynq_ps_mio, zynq_power_decoupling, zynq_pl (only reference numbers moved). Sheet rows above updated to the new refs. Zynq still on 5 refs (U3101/U3201/U3301/U3401/U3501).
- 12/21: Zynq_PS_MIO refs re-confirmed against saved file after re-annotation (wiring unchanged): SRST B10 = R3320 12k / C3306 100nF / SW3302, user button E12 (MIO42) = R3317 10k / SW3301.
- 12/21: Pmod connector-side labels renamed *_C (200R no longer shorted), SDR_TXNRX typo fixed, EXP labels are EXP_1..EXP_26. Connectors not verified yet: JA9 ESD pending (R730 still on leftover local label JA5). Backup connectors.kicad_sch.bak-20261221.
- 12/21: Ryan fixed JA9 (R730 ESD now on JA9_C, JA5 label gone). Connectors verified: KiCad netlist matches section 10 with 0 mismatches, ERC same_local_global_label 0, only easyeda pin-type warnings and expected single global labels. Next: gb_eth (PHY #1), then PHY #2 sheet, then Zynq_PL last (labels on bank 34/35 balls, PUDC_B 1k, NC unused).
- 12/22: gb_eth (PHY #1) built by Ryan and verified. Claude redrew RTL8211F-CG, HR911130A, X322525MOB4SI symbols in the easyeda2kicad lib (pins, names, footprints unchanged; HR911130A pins renamed CT, BS_CAP, GRN_A/K, YEL_A/K) and added a hidden `LCSC` field to 36 easyeda2kicad symbols (lib backup easyeda2kicad.kicad_sym.bak-20261222 in Documents\Kicad\easyeda2kicad). Fixes during review: R601 pull-up moved off the 1.8V Zynq pin to PHYRSTB, U601 A/Y swapped to correct direction, C618 100nF added on CT, BS_CAP and YEL_K to GND, R610 replaced by R622 1k. Claude added LCSC fields on L601 (C167869) and R616 (C145071) and one junction at R601 pin 2 (72.39, 68.58) that KiCad needed to join it to phyrstb; netlist identical apart from those. Sheet backups in backup_20261222_gb_eth\. Next: PHY #2 sheet (gb_eth_2.kicad_sch, empty), then Zynq_PL.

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
- 12/22 gb_eth: U601 SN74LVC1G07 was wired backwards (Zynq on Y, PHY on A) and R601 pulled the 1.8V MIO40 pin to 3.3V. R601 pin 2 then sat mid-wire with no junction (netcheck.py counts that as connected, KiCad does not: trust kicad-cli netlist/ERC for T-joins). All fixed.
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
2. **DONE 12/21. Connectors sheet:** see section 10 for the pin plan. MIO43-51 header (1.8V, +1V8 + GND only), Pmod JA + JB (bank 34, 200R series each signal), EXP 26-pin bank 34 breakout, LVDS expansion connector (bank 35 17 pairs + 7 bank 34 control). Second RJ45 for PHY #2 lives on its own sheet.
3. **DONE 12/22. gb_eth (PHY #1, PS):** RTL8211F, VDDIO 1.8V (matches bank 501). TX already has 22R on PS_MIO sheet; add RX 22R near PHY, MDIO 1.5k pull-up to 1V8, ETH_INT_N pull-up, PHY reset from ETH_RST_N_1V8 (MIO40) through SN74LVC1G07 (open-drain, pull-up to PHY reset domain), 25 MHz crystal, strap resistors, RJ45 with magnetics, center taps per datasheet.
4. **DONE 12/17. Zynq_DDR3 + ddr3_module:** 2x MT41K256M16 (32-bit), VRN 100R to 1V35, VRP 100R to GND, DDR_VREF to VREF pins, VTT +0V675 to terminations (never join DDR_VREF and +0V675), fly-by address/command.
   DDR3L_memory done 12/17.
5. **PHY #2 on PL (bank 35, 2.5V RGMII):** second RTL8211F with VDDIO 2.5V, RXC on an MRCC/SRCC pin, own RJ45. This is the trading pipeline port.
6. **Zynq_PL:** PL clock, bank 34 header nets, bank 35 PHY #2 nets.
7. ERC, footprint assignment check, then layout.

## 10. I/O allocation plan (approved by Ryan 12/17, drawn 12/21: Connectors done; Zynq_PL ends pending)

Approved 12/17 by Ryan: label names JA1-JA10, JB1-JB10, EXP_1-EXP_26 (Ryan's choice 12/21, replacing EXP1-EXP26), LVDS0-16_P/N, SDR_*, ETH2_*, and PUDC_B (U13) 1k to +3V3.
Parts approved by Ryan 12/17: J_MIO A2541WV-2x6P C225521; J_JA/J_JB PM254-2-06-W-8.5 C2897426 (x2); J_EXP KH-2.54PH180-2X16P-L8.9 C5157639; J_LVDS Samtec QSH-030-01-L-D-A C2909821 (mate QTH-030-01-L-D-A, LCSC stock 6); 16x 200R 0402 C25087 + 16x CG0402MLU-3.3G C2655393 on Pmod I/O; 3x PTC 0805L050WR C207022 on JA_3V3/JB_3V3/EXP_3V3; 6x 10uF C15525, 7x 100nF C307331; PUDC_B 1k C11702 on Zynq_PL.
J_LVDS pinout: odd pins 1-55 LVDS0-13 P/N (pairs 4n+1/4n+3), 57/59 GND; even 2-12 LVDS14-16, 14 GND, 16-28 SDR_SPI_CLK/MOSI/MISO/CS_N/RESET_N/EN/TXNRX, 30 GND, 32-38 +5V, 40-46 +3V3, 48-50 +2V5, 52-60 GND.
J_EXP: pin n = EXP_n (1-26), 27/28 EXP_3V3, 29-32 GND.

Capabilities: Ethernet/fintech (core), SDR via LVDS daughterboard, robot via bank 34. LVDS outputs and DIFF_TERM need VCCO 2.5V in an HR bank, so all LVDS is on bank 35; slow 3.3V I/O is on bank 34.

Bank 35 (2.5V, 50 pins):
- PHY #2 RGMII (16): RX in byte group T2, TX in T3.
  ETH2_RXC H16 (L13P_MRCC) | ETH2_RX_CTL H17 (L13N) | ETH2_RXD0 G17 (L16P) | ETH2_RXD1 G18 (L16N) | ETH2_RXD2 G19 (L18P) | ETH2_RXD3 G20 (L18N)
  ETH2_TXC H15 (L19P) | ETH2_TX_CTL G15 (L19N_VREF) | ETH2_TXD0 M14 (L23P) | ETH2_TXD1 M15 (L23N) | ETH2_TXD2 K14 (L20P) | ETH2_TXD3 J14 (L20N)
  ETH2_MDC J15 (IO_25) | ETH2_MDIO G14 (IO_0) | ETH2_INT_N J20 (L17P) | ETH2_RST_N H20 (L17N)
- LVDS expansion (17 pairs, LVDSn_P/LVDSn_N):
  LVDS0 K17/K18 (L12 MRCC, clock in) | LVDS1 L16/L17 (L11 SRCC) | LVDS2 J18/H18 (L14 SRCC)
  LVDS3 C20/B20 (L1) | LVDS4 B19/A20 (L2) | LVDS5 E17/D18 (L3) | LVDS6 D19/D20 (L4) | LVDS7 E18/E19 (L5) | LVDS8 F16/F17 (L6)
  LVDS9 M19/M20 (L7) | LVDS10 M17/M18 (L8) | LVDS11 L19/L20 (L9) | LVDS12 K19/J19 (L10) | LVDS13 F19/F20 (L15) | LVDS14 N15/N16 (L21) | LVDS15 L14/L15 (L22) | LVDS16 K16/J16 (L24)
  AD9363/AD9361 LVDS example: DATA_CLK LVDS0, FB_CLK LVDS1, RX_FRAME LVDS2, RX_D0-5 LVDS3-8, TX_D0-5 LVDS9-14, TX_FRAME LVDS15, LVDS16 spare.

Bank 34 (3.3V, 50 pins):
- PUDC_B U13 (L3P): 1k to +3V3 (I/O high-Z during configuration). Not a user pin.
- Pmod JA (200R series each): JA1 T11 (L1P), JA2 T10 (L1N), JA3 T12 (L2P), JA4 U12 (L2N), JA7 V12 (L4P), JA8 W13 (L4N), JA9 T14 (L5P), JA10 T15 (L5N). Pins 5/11 GND, 6/12 +3V3.
- Pmod JB (200R series each): JB1 Y16 (L7P), JB2 Y17 (L7N), JB3 W14 (L8P), JB4 Y14 (L8N), JB7 T16 (L9P), JB8 U17 (L9N), JB9 V15 (L10P), JB10 W15 (L10N).
- SDR control to LVDS connector (7, 3.3V, daughterboard level-shifts): SDR_SPI_CLK V13 (L3N), SDR_SPI_MOSI P14 (L6P), SDR_SPI_MISO R14 (L6N_VREF), SDR_SPI_CS_N R19 (IO_0), SDR_RESET_N T19 (IO_25), SDR_EN P15 (L24P), SDR_TXNRX P16 (L24N).
- EXP breakout (26, robot: PWM/DIR, encoders, servo, I2C/SPI/UART, CAN via EMIO + transceiver): EXP_1/EXP_2 U14/U15 (L11 SRCC), EXP_3/EXP_4 U18/U19 (L12 MRCC), EXP_5/EXP_6 N18/P19 (L13 MRCC), EXP_7/EXP_8 N20/P20 (L14 SRCC), EXP_9/EXP_10 T20/U20 (L15), EXP_11/EXP_12 V20/W20 (L16), EXP_13/EXP_14 Y18/Y19 (L17), EXP_15/EXP_16 V16/W16 (L18), EXP_17/EXP_18 R16/R17 (L19), EXP_19/EXP_20 T17/R18 (L20), EXP_21/EXP_22 V17/V18 (L21), EXP_23/EXP_24 W18/W19 (L22), EXP_25/EXP_26 N17/P18 (L23).

PS MIO header (bank 501, 1.8V): A9 F13 B15 D16 B14 B12 C12 B13 B9 (MIO43-51) + +1V8 + GND. No +3V3 on this header (1.8V I/O, avoid plugging 3.3V modules).
Open: PHY #2 RGMII delay choice (PHY-internal vs FPGA IDELAY), PL clock oscillator. (Connector parts and Pmod 3V3 current limit decided 12/17, see parts line above.)

Design guide doc (claude.ai artifact): a890e836-dffe-43ef-ba9e-53f4efdd4a69 (tabs: Parts, KiCad structure, Sheet-by-sheet parts, Use cases incl. FPGA trading pipeline).
Reference PDF: ZettBrett Reloaded Rev B schematic.
