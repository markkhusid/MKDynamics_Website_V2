# OPA365 Figure 8-5 — KiCad layout

Created with Grok Build

The board in `import_ltspice` is the Figure 8-5 filter from the KiCad schematic. The outline is 42 mm by 28 mm. The project thickness is 1.6 mm. Copper is on the front layer `F.Cu` and the back layer `B.Cu`.

```{figure} images/fig85_kicad_pcb.png
:class: clickable-figure

Top copper and silkscreen. The board is 42 mm by 28 mm.
```

## Parts on the board

R1, R2, R3, and R4 use `Resistor_SMD:R_0805_2012Metric`. C1 and C2 use `Capacitor_SMD:C_0805_2012Metric`. `U1` uses `Package_TO_SOT_SMD:SOT-23-5`. `J1` uses `Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical`. The simulation sources `V1`, `V2`, and `V3` have no footprints.

Top silkscreen labels the header pins VIN, GND, VOUT, VCC, and VEE, and places the text "OPA365 Fig 8-5" on the board.

## Copper

The bottom layer is a GND zone. Its outline sits 0.4 mm inside the board edge. Traces run on both the front and back copper. Five vias join the front routing to the bottom plane.
