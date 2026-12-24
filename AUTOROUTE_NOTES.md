# Claude auto-route experiment (do not order this board)

Started from main at 63b1456. Only the board file, project rules (.kicad_pro) and custom rules (.kicad_dru) differ from main.
Layer stack and rules are the unapproved stage 2 proposal (JLC08161H-3313). Supply layers and shapes are assumptions for this branch only.

KiCad 10.0.9 rule check: 0 open connections (499 on main), 0 shorts, 0 spacing errors.
78 errors remain: 64 ground pads with only one thermal spoke, 14 from library parts that show the same errors on main
(U206 heat holes, the mounting holes of both Ethernet jacks and the microSD socket).
385 warnings remain: 199 because the check ran without Ryan's footprint libraries, 180 silkscreen, 6 pad-hole warnings from library parts.

Measured from the saved board (trace delay only, Zynq package delay not included):
- DDR data groups: within 3 ps of their strobe. Rule is 10 ps.
- DDR address and clock: Zynq to chip 1 spread 81 ps, chip 1 to chip 2 spread 85 ps, CK_P and CK_N 32 ps apart. Fails the 10 ps rule.
- RGMII: within 1 ps of the clock on both PHYs, except ETH_TXD1 at 29 ps. Rule is 50 ps.
- Ethernet jack pairs: worst mismatch 13 ps, pairs run side by side only 46 to 85 % of the way.

Changes from the placement on main: U502 turned to 0 degrees, U602 and U702 turned to 180, buck converters U201/U202/U204/U205 turned
and moved about 3 mm toward their coils, D3202 moved next to the USB-C connector, crystals and PHY coils moved closer to their chips,
U206 placed, small-part reference text hidden. The four unnumbered heat holes of U206 were put on GND.
