# LTC4364-2 surge stopper — 12 V pass, 92 V for 150 ms

Created with Grok Build

This is the front-page [LTC4364](https://www.analog.com/en/products/ltc4364.html) application with R3 = 10 mΩ and a 4 Ω test load. The path is VIN → Q1 → Q2 → R3 → OUT. Q1 is an FDB33N25 and Q2 is an FDB3682. The datasheet PDF and the vendor SPICE macromodel are not on this site.

The Python package the notebooks import is `surge_stopper_design/` in this folder. The notebooks below keep the outputs from the study. They were not re-run for this page.

## Operating point

| Case | Result |
|------|--------|
| 12 V, 4 Ω | Pass-through. 2.91 A, VOUT 11.65 V, Q1 about 0.65 W typical |
| 92 V, 4 Ω | Current limit. 5.00 A, VOUT 20.0 V, Q1 about 359 W, fault at 54 ms |
| 92 V, 0.5 A | Voltage clamp at 26.8 V. Comparison with the datasheet front-page load, not the shipped load |
| Sense | R3 = 10 mΩ. The 12 V drop stays under the 45 mV minimum trip |
| KiTherm, still air, 25 °C | Baseline mesh: Q1 package 43.5 °C, Q2 package 35.2 °C. Fine mesh: Q1 43.6 °C, Q2 35.2 °C. Junction is the tab temperature plus datasheet RθJC |

R9 at 92 V is 0.34 W against a 0.125 W derated limit (FAIL). The 4 Ω fault time is 54 ms, so HGATE turns off before the 150 ms pulse ends (FAIL). Q1 P²t has no FDB33N25 SOA number (GAP). The 12 V KiTherm junctions pass. This screen is not a hardware qualification.

```{figure} images/05_ltspice_schematic.png
:class: clickable-figure

LTspice sheet of the nominal surge stopper.
```

```{figure} images/01_power_path.png
:class: clickable-figure

Power path from VIN through Q1, Q2, and the sense resistor to the load.
```

## Notebooks

::::{grid} 2 2 2 2

:::{grid-item-card}
:link: 01_analytical_operating_point

01 — Analytical operating point
^^^
```{image} images/01_kicad_schematic.png
:height: 200
```
:::

:::{grid-item-card}
:link: 02_ltspice

02 — LTspice
^^^
```{image} images/05_ltspice_nominal.png
:height: 200
```
:::

:::{grid-item-card}
:link: 03_monte_carlo

03 — Monte Carlo
^^^
```{image} images/04_mc_vreg.png
:height: 200
```
:::

:::{grid-item-card}
:link: 04_worst_case

04 — Grouped corners
^^^
```{image} images/03_corners.png
:height: 200
```
:::

:::{grid-item-card}
:link: 05_sensitivity

05 — One-at-a-time spans
^^^
```{image} images/07_tornado_vreg.png
:height: 200
```
:::

:::{grid-item-card}
:link: 06_derating_soa

06 — Derating and SOA
^^^
```{image} images/08_power.png
:height: 200
```
:::

:::{grid-item-card}
:link: 07_temperature_sweep

07 — Temperature
^^^
```{image} images/06_temperature.png
:height: 200
```
:::

:::{grid-item-card}
:link: 08_ngspice_vs_analytical

08 — ngspice cross-check
^^^
```{image} images/02_ngspice.png
:height: 200
```
:::

:::{grid-item-card}
:link: 09_supply_budget

09 — Supply budget
^^^
```{image} images/09_supply.png
:height: 200
```
:::

:::{grid-item-card}
:link: 10_time_domain

10 — Piecewise waveform
^^^
```{image} images/10_waveform.png
:height: 200
```
:::

:::{grid-item-card}
:link: 11_limits_and_faults

11 — Faults
^^^
```{image} images/11_faults.png
:height: 200
```
:::

:::{grid-item-card}
:link: 12_kicad_pcb

12 — KiCad board, layer by layer
^^^
```{image} images/12_layer_top.png
:height: 200
```
:::

:::{grid-item-card}
:link: 13_backplane_routing

13 — Backplane placement and routing
^^^
```{image} images/13_backplane_routing.gif
:height: 200
```
:::

:::{grid-item-card}
:link: 14_kitherm_mosfets

14 — KiTherm, Q1 and Q2
^^^
```{image} images/14_thermal_top.png
:height: 200
```
:::

:::{grid-item-card}
:link: kicad.md

KiCad board
^^^
```{image} images/12_pcb_top.png
:height: 200
```
:::

:::{grid-item-card}
:link: betterspice

BetterSPICE, running live
^^^
```{image} images/13_betterspice_schematic.png
:height: 200
```
:::

::::
