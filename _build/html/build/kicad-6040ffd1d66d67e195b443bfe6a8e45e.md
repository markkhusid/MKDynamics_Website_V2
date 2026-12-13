# OPA365 Figure 8-5 — KiCad

Created with Grok Build

The KiCad project `import_ltspice` is the Figure 8-5 filter taken from the LTspice sheets. The wires land on the pins. `J1` is a 2.54 mm header for VIN, GND, VOUT, VCC, and VEE. The board is 42 mm by 28 mm, and the bottom layer is a ground plane.

::::{grid} 2 2 2 2

:::{grid-item-card}
:link: kicad_schematic

KiCad schematic
^^^
```{image} images/fig85_kicad_sch.png
:height: 200
```
The same network in KiCad. `V1`, `V2`, and `V3` are simulation sources and are not on the board.
:::

:::{grid-item-card}
:link: kicad_layout

KiCad layout
^^^
```{image} images/fig85_kicad_pcb.png
:height: 200
```
Top copper and silkscreen. `U1` is SOT-23-5. The passives are 0805.
:::

:::{grid-item-card}
:link: kicad_3d

3D view
^^^
```{image} images/fig85_kicad_3d.png
:height: 200
```
KiCad 3D view of the same layout.
:::

::::
