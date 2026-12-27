# STPSC10H065B DPAK at 6 A

Created with Grok Build

An ST STPSC10H065B-TR SiC Schottky diode in a DPAK, on the same 50 mm by 40 mm board as the [20 A SMD diode study](../KiTherm_20A_SMD_Diode/kitherm_20a_smd_diode.md). The run is steady state in still air with [KiTherm](https://github.com/samerps/KiTherm) 0.4.0. KiTherm builds the mesh with Gmsh and solves the temperature with SPARTA. The mesh files are not on this site. The solve was not re-run here.

A follow-up puts [four of these diodes in parallel](../KiTherm_STPSC10H065B_DPAK_4x_6A/stpsc10h065b_4x_6a.md) and shares the same 6 A among them.

## Device and board

The diode is an STPSC10H065B-TR. The datasheet ratings used here are from ST DS9226 rev 8: a maximum junction temperature of 175 °C, and a maximum junction-to-case resistance of 1.5 °C/W for the DPAK (Table 2, typical 1.25 °C/W).

The board is `stpsc10h065b_dpak.kicad_pcb`, drawn in KiCad 10. It is 50 mm by 40 mm, 1.6 mm thick, two layers, with 2 oz copper (70 µm) on each side. Reference `D1` uses the footprint `Package_TO_SOT_SMD:TO-252-2`. The tab, pin 2, is the cathode. Pin 3 is the anode. Pin 1 is no-connect. The footprint origin is (118, 100) mm, the same point used for the D2PAK study.

The top copper has a cathode pour from the tab to the right edge and an anode pour on the left. The bottom copper is a cathode plane. Net `CATHODE` has a 6 by 6 grid of 36 thermal vias under the tab: 0.3 mm drill, 0.6 mm pad. The pitch is 1.021 mm in x and 0.806 mm in y, scaled from the 1.5 mm D2PAK grid to this smaller tab. The cathode pour starts 0.8 mm left of the tab's left edge, at x = 115.26 mm. The anode pour ends 0.35 mm right of the anode pad, at x = 114.41 mm. The design-rule check reported no violations.

`make_board.py` builds that board. `setup_project.py` writes the package model, the copper thickness, and the still-air boundaries. `stpsc10h065b_dpak.thermal.json` is the project.

## Power

The heat source is the DC conduction loss, forward voltage times 6 A. The forward voltage is read from datasheet Figure 1, about ±0.02 V:

| Junction temperature | Forward voltage at 6 A |
|---|---:|
| 25 °C | 1.32 V |
| 100 °C | 1.42 V |
| 150 °C | 1.53 V |
| 175 °C | 1.60 V |

The solved junction is hotter than 175 °C, past the last curve on that figure. The 150 °C to 175 °C slope, 0.0029 V/°C, was extended and the power was iterated until the loss and the temperature agreed. The consistent point is 10.228 W, about 1.70 V at 6 A. That voltage is an extrapolation.

The datasheet conduction-loss formula, 1.35 times the average current plus 0.115 times the square of the RMS current, gives 12.24 W at 6 A DC. This page uses the iterated 10.228 W.

The passes were 9.000 W, 9.618 W, 10.058 W, 10.183 W, 10.218 W, and 10.228 W. At 9.618 W, the 175 °C curve, the tab is 185.71 °C and the junction estimate is about 200 °C.

## Simulation

The case is `still_air_6A`. The ambient temperature is 25 °C. Surfaces radiate with emissivity 0.9. The convection coefficient is 16.09 W/m²K on the top and the edges, and 8.05 W/m²K on the bottom.

The moulded body is the heat source, with an effective conductivity of 20 W/m·K. The tab and the leads conduct heat at 260 W/m·K. Solder is 58 W/m·K. Copper is 398 W/m·K. The source uses the exposed-pad preset and contacts the pads. The solver reports the package temperature. It does not resolve the die.

The mesh has 51,918 nodes and 245,356 tetrahedra.

## Results

| Quantity | STPSC10H065B DPAK, 10.228 W | 20TQ045S D2PAK, 1.4 W |
|---|---:|---:|
| Power | 10.228 W | 1.4 W |
| Package Tmax | 208.85 °C | 48.25 °C |
| Model Tmin | 105.12 °C | 37.78 °C |
| Package-to-surroundings Rth | 17.98 K/W | 16.60 K/W |
| Tab solid Tmax | 194.66 °C | 47.28 °C |
| Junction estimate | 210.0 °C | 49.38 °C |

The junction estimate uses the tab temperature and the datasheet junction-to-case resistance. It is not a KiTherm output. 194.66 °C plus 10.228 W times 1.50 °C/W is 210.0 °C. The 175 °C limit is exceeded by about 35 °C. The tab itself is about 195 °C. This screen is not a hardware qualification.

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

Top and bottom temperature at 10.228 W in still air. The color scale runs from the coldest point of the model to the package peak.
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
