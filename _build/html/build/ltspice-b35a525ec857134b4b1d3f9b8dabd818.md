# OPA365 Figure 8-5 — LTspice study

Created with Grok Build

## The circuit

These notebooks analyze the filter published as **Figure 8-5** in the Texas Instruments OPAx365 datasheet (literature number **SBOS365G**): a second-order Butterworth, 500 kHz, multiple-feedback low-pass filter.

The published values are R1 = 549 Ω, R2 = 1.24 kΩ, R3 = 549 Ω, C1 = 1 nF, and C2 = 150 pF. DC gain is −1. The figure below is the LTspice sheet of those values. The datasheet PDF and the TI SPICE macromodel are not included here. Datasheet: [OPAx365 (SBOS365)](https://www.ti.com/lit/gpn/OPA365).

The ±0.1 % resistor tolerance, ±1 % capacitor tolerance, 0805 resistor rating, and 50 V capacitor rating are assumptions of this study. They are not printed on Figure 8-5. The study uses ±2.5 V supplies so the inverted output is not clipped. The passband transient is a 250 kHz sine, 1 V peak, with no offset.

Notebooks 2 through 6 compare that transient with ngspice and LTspice. Notebook 7 adds the DC sensitivity of the output voltage. Notebook 8 charts the applied voltage and power against the rating and the derating limit.

The Python package that the notebooks import is `mfb_design/` in this folder. Netlists and the LTspice sheets are in the public repository [OPA365_Fig85_MFB](https://github.com/markkhusid/OPA365_Fig85_MFB).

```{figure} images/fig85_ltspice.png
:class: clickable-figure

LTspice sheet `Figure_8_5_MFB_500kHz_ac.asc`. The transient sheet changes only the source.
```

## Analyses

::::{grid} 2 2 2 2

:::{grid-item-card}
:link: 01_analytical_transfer

01 — Analytical Transfer Function
^^^
```{image} images/01_bode.png
:height: 200
```
:::

:::{grid-item-card}
:link: 02_ngspice_vs_analytical

02 — ngspice vs Analytical
^^^
```{image} images/02_ngspice.png
:height: 200
```
:::

:::{grid-item-card}
:link: 03_ltspice_vs_analytical

03 — LTspice vs Analytical
^^^
```{image} images/03_ltspice.png
:height: 200
```
:::

:::{grid-item-card}
:link: 04_worst_case

04 — Worst Case
^^^
```{image} images/04_worst_case.png
:height: 200
```
:::

:::{grid-item-card}
:link: 05_monte_carlo

05 — Monte Carlo
^^^
```{image} images/05_monte_carlo.png
:height: 200
```
:::

:::{grid-item-card}
:link: 06_temperature_sweep

06 — Temperature Sweep
^^^
```{image} images/06_temperature.png
:height: 200
```
:::

:::{grid-item-card}
:link: 07_sensitivity

07 — Sensitivity
^^^
```{image} images/07_sensitivity.png
:height: 200
```
:::

:::{grid-item-card}
:link: 08_derating

08 — Derating
^^^
```{image} images/08_derating.png
:height: 200
```
:::

::::

## From the sheet to a board

The KiCad project `import_ltspice` is this filter with the wires on the pins. `J1` is a 2.54 mm header for VIN, GND, VOUT, VCC, and VEE. The board is 42 mm by 28 mm, and the bottom layer is a ground plane.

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
