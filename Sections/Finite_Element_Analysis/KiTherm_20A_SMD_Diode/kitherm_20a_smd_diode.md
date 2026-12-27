# KiTherm: 20 A SMD diode thermal analysis

Created with Grok Build

A Vishay 20TQ045S Schottky diode on a small two-layer board, solved with [KiTherm](https://github.com/samerps/KiTherm) 0.4.0. The run is steady state in still air. KiTherm builds the mesh with Gmsh and solves the temperature with its own solver. The same board shape is used again for an [STPSC10H065B-TR at 6 A](../KiTherm_STPSC10H065B_DPAK_6A/stpsc10h065b_6a.md) and for [four of those diodes sharing 6 A](../KiTherm_STPSC10H065B_DPAK_4x_6A/stpsc10h065b_4x_6a.md).

The [notebook](KiTherm_20A_SMD_Diode_thermal.ipynb) holds the saved results and the plots. The [HOWTO](HOWTO_KiTherm_diode_thermal.md) is the same workflow for another diode. The mesh files are not on this site. The notebook was not re-run here.

## Device and board

The diode is a 20TQ045S in a D2PAK (TO-263-2). The datasheet ratings used here are 20 A, 45 V, a maximum junction-to-case resistance of 1.50 °C/W for DC, and a maximum junction temperature of 150 °C.

The board is `diode_20a.kicad_pcb`, drawn in KiCad 10.0. It is 50 mm by 40 mm, 1.6 mm thick, two layers, with 2 oz copper (70 µm) on each side. Reference `D1` uses the footprint `Package_TO_SOT_SMD:TO-263-2`. Net `CATHODE` has a 6 by 6 grid of 36 thermal vias: 0.3 mm drill, 0.6 mm pad, 1.5 mm pitch. The design-rule check reported no violations.

`make_board.py` builds that board. `setup_project.py` writes the package model, the copper thickness, and the still-air boundaries. `diode_20a.thermal.json` is the baseline project. `diode_20a_fine.thermal.json` is the same case with a finer mesh.

## Simulation

The case is `still_air_5A`. The ambient temperature is 25 °C. Surfaces radiate with emissivity 0.9. The convection coefficient is 16.09 W/m²K on the top and the edges, and 8.05 W/m²K on the bottom. D1 dissipates 1.4 W, about 5 A of DC, not the 20 A rating. A bare board in still air is not a 20 A heatsink.

The moulded body is the heat source, with an effective conductivity of 20 W/m·K. The tab and the leads conduct heat at 260 W/m·K. Copper is 398 W/m·K. The solver reports the package temperature. It does not resolve the die.

## Results

| Quantity | Baseline mesh | Fine mesh |
|---|---:|---:|
| Package Tmax | 48.25 °C | 48.29 °C |
| Model Tmin | 37.78 °C | 37.27 °C |
| Package-to-surroundings Rth | 16.60 K/W | 16.64 K/W |
| Tab solid s2 Tmax | 47.28 °C | 47.33 °C |

The fine mesh moves the package peak by 0.048 K.

The junction estimate uses the baseline tab temperature and the datasheet junction-to-case resistance. It is not a KiTherm output. 47.28 °C plus 1.4 W times 1.50 °C/W is 49.38 °C. That is far below the 150 °C limit at this 1.4 W load.

```{figure} figures/board_top_render.png
:width: 720
:align: center

Top of the board. D1 sits between the anode pour and the cathode pour.
```

```{figure} figures/board_bottom_render.png
:width: 720
:align: center

Bottom of the board. The cathode plane and the 36 thermal vias.
```

```{figure} figures/temperature_top_bottom.png
:width: 900
:align: center

Top and bottom temperature at 1.4 W in still air. The color scale runs from the coldest point of the model to the package peak.
```

```{figure} figures/temperature_section.png
:width: 800
:align: center

A section through D1 and the tab, and the same section zoomed on the package.
```

```{figure} figures/temperature_profile.png
:width: 720
:align: center

Surface temperature along the line through D1.
```
