# Four STPSC10H065B DPAKs sharing 6 A

Created with Grok Build

Four ST STPSC10H065B-TR SiC Schottky diodes share 6 A on the same 50 mm by 40 mm board as the [single DPAK at 6 A](../KiTherm_STPSC10H065B_DPAK_6A/stpsc10h065b_6a.md). The run is steady state in still air with [KiTherm](https://github.com/samerps/KiTherm) 0.4.0. KiTherm builds the mesh with Gmsh and solves the temperature with SPARTA. The mesh files are not on this site. The solve was not re-run here.

## Device and board

Each part is an STPSC10H065B-TR in a DPAK. The datasheet ratings used here are from ST DS9226 rev 8: a maximum junction temperature of 175 °C, and a maximum junction-to-case resistance of 1.5 °C/W for the DPAK (Table 2).

The board is `stpsc10h065b_dpak_4x.kicad_pcb`, drawn in KiCad 10. It is 50 mm by 40 mm, 1.6 mm thick, two layers, with 2 oz copper (70 µm) on each side. D1 and D2 are on the top, side by side, at (118, 94) mm and (118, 106) mm. D3 is under D1 and D4 is under D2, flipped so each tab stays on the right and sits under the tab above it. The centre spacing is 12 mm. The courtyard gap between neighbours is about 4.9 mm.

Each part uses `Package_TO_SOT_SMD:TO-252-2`. The tab is the cathode. Each tab has its own cathode pour on its own side, starting 0.8 mm left of the tab, at x = 115.26 mm. The two cathode pours on a side are split by a 1 mm gap at y = 100 mm, then joined by a 1 mm link near x = 147 mm. Each anode pour is on the left and ends at x = 114.41 mm. Four anode vias, 0.3 mm drill, join the top and bottom anode pours.

Each tab pair has its own 6 by 6 via grid: 0.3 mm drill, 0.6 mm pad, pitch 1.021 mm by 0.806 mm. Those vias tie the top tab to the bottom tab under it. The design-rule check reported no violations and no unconnected pads.

`make_board.py` builds that board. `setup_project.py` writes the package models, the copper thickness, and the still-air boundaries. `stpsc10h065b_dpak_4x.thermal.json` is the project.

## Power

Equal current sharing is an assumption: 6 A divided by four is 1.5 A per part. Datasheet Figure 1, read at 1.5 A, shows the temperature curves in one band from about 0.95 V to about 1.02 V. The curves cross near 2 A, so at 1.5 A the temperature dependence is small. This page uses the middle of that band, 0.99 V. The loss is 0.99 V times 1.5 A, which is 1.485 W per part and 5.940 W for the board.

The result sits in that same band, so the loss was not iterated further.

## Simulation

The case is `still_air_4x_6A`. The ambient temperature is 25 °C. Surfaces radiate with emissivity 0.9. The convection coefficient is 16.09 W/m²K on the top and the edges, and 8.05 W/m²K on the bottom.

KiTherm places the far face of every part, including the bottom-side parts, in the up-facing group. Those downward faces were assigned the down-facing condition instead, h = 8.05 W/m²K and emissivity 0.9. At 1.5 W per part that change raised the temperatures by about 0.6 K.

The moulded body of each diode is a heat source, with an effective conductivity of 20 W/m·K. The tab and the leads conduct heat at 260 W/m·K. Solder is 58 W/m·K. Copper is 398 W/m·K. Each source uses the exposed-pad preset and contacts the pads. The solver reports the package temperature. It does not resolve the die.

The mesh has 94,032 nodes and 466,453 tetrahedra.

## Results

The junction estimate is the tab temperature plus 1.485 W times 1.50 °C/W. It is not a KiTherm output.

| Part | Side | Package Tmax | Tab Tmax | Junction estimate | Margin to 175 °C |
|---|---|---:|---:|---:|---:|
| D1 | top | 103.98 °C | 102.60 °C | 104.82 °C | 70.2 K |
| D2 | top | 104.22 °C | 103.04 °C | 105.27 °C | 69.7 K |
| D3 | bottom | 104.54 °C | 103.28 °C | 105.51 °C | 69.5 K |
| D4 | bottom | 104.35 °C | 102.89 °C | 105.12 °C | 69.9 K |

The coldest point in the model is 72.63 °C. The hottest part is D3. Its junction estimate, 105.5 °C, is about 70 K under the 175 °C limit.

The board thermal resistance from the hottest package is (104.54 °C - 25 °C) / 5.940 W = 13.39 K/W. KiTherm's per-part resistance, the part's own rise divided by its 1.485 W, is about 53.2 K/W to 53.6 K/W. That figure includes heat from the other three diodes.

| | Single DPAK at 6 A | Four DPAKs sharing 6 A |
|---|---:|---:|
| Total power | 10.228 W | 5.940 W |
| Hottest package Tmax | 208.85 °C | 104.54 °C |
| Hottest junction estimate | 210.0 °C | 105.5 °C |

The four-diode junction estimate is about 104 K cooler. Each diode then runs near 0.99 V, against the extrapolated 1.70 V of the single diode at 6 A, and the heat is spread over four packages on both sides of the board. This screen is not a hardware qualification.

```{figure} figures/board_top_render.png
:width: 720
:align: center

Top of the board. D1 and D2 sit between the anode pours and their cathode pours.
```

```{figure} figures/board_bottom_render.png
:width: 720
:align: center

Bottom of the board. D3 and D4, the cathode pours, and the thermal vias.
```

```{figure} figures/temperature_top_bottom.png
:width: 900
:align: center

Top and bottom temperature at 1.485 W per diode. The color scale runs from the coldest point of the model to the hottest package.
```

```{figure} figures/temperature_section.png
:width: 800
:align: center

A section through the packages and the tabs.
```

```{figure} figures/temperature_profile.png
:width: 720
:align: center

Surface temperature along the line through the diodes.
```
