# OPA365 Figure 8-5 — KiCad schematic

Created with Grok Build

The KiCad project `import_ltspice` copies the Figure 8-5 multiple-feedback low-pass from `Figure_8_5_MFB_500kHz_ac.asc` and `Figure_8_5_MFB_250kHz_tran.asc`. Those two LTspice sheets are the same network. This sheet lands the wires on the pins. In the `.asc` files, R1 and R2 are rotated off the wires, and the +IN ground wire runs through the −IN pin.

```{figure} images/fig85_kicad_sch.png
:class: clickable-figure

KiCad schematic. `J1` is the board header. `V1`, `V2`, and `V3` stay off the board.
```

## Parts

| Reference | Value | Where it goes |
| --- | --- | --- |
| R1 | 549 Ω | 0805 on the board |
| R2 | 1.24 kΩ | 0805 on the board |
| R3 | 549 Ω | 0805 on the board |
| R4 | 10 kΩ | 0805 on the board. This is the LTspice load `Rload`. |
| C1 | 1 nF | 0805 on the board |
| C2 | 150 pF | 0805 on the board |
| U1 | OPA365 | SOT-23-5 on the board. The symbol is `OPA365xxDBV`. |
| J1 | I/O | 2.54 mm 1×5 header on the board |
| V1 | AC 1 | Simulation source. LTspice name `V_in`. Not on the board. |
| V2 | 2.5 V | Simulation source. LTspice name `Vcc`. Not on the board. |
| V3 | −2.5 V | Simulation source. LTspice name `Vee`. Not on the board. |

The 0805 footprints, the 0.1 % resistor tolerance, and the 1 % capacitor tolerance come from the study notes. They are not in the `.asc` files.

This sheet sets `V1` to AC 1 and places `.ac dec 50 10 50Meg` on the drawing. The transient case changes only that source, to `SINE(0 1 250k)`, and uses `.tran 0 100u 0 8n`. `V3` is −2.5 V with its positive pin on VEE, matching the LTspice source.

## Op-amp

`U1` is the SOT-23-5 OPA365. The package pins are 1 OUT, 2 V−, 3 +IN, 4 −IN, and 5 V+. `Sim.Pins` maps those package pins onto the subcircuit order +IN, −IN, V+, V−, OUT.

`Sim.Library` is `spice/OPA365_pinorder.lib`. That file is a pin-order shell, not the Texas Instruments macromodel. Its subcircuit is named `OPA365` and holds a 1 TΩ resistor from the non-inverting input to ground. To simulate the TI model, point `Sim.Library` at `models/opa365/OPA365.lib` from literature number SBOC133A.

## Header

`J1` is the connection to the board:

| Pin | Net |
| --- | --- |
| 1 | VIN |
| 2 | GND |
| 3 | VOUT |
| 4 | VCC |
| 5 | VEE |
