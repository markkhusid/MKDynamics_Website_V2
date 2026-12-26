# LTC4364-2 surge stopper — KiCad

Created with Grok Build

The board is 70 mm × 50 mm and 1.6 mm thick, with four copper layers. `F.Cu` and `B.Cu` carry the parts and the signals. `In1.Cu` is a solid ground. `In2.Cu` has no pour. The KiTherm project uses 70 µm copper.

U1 is an MSOP-16 with no exposed pad. Q1 and Q2 are TO-263-2. J2 is the external load. Rload is not a board resistor. C4 is 22 µF. R4 is 10 Ω between HGATE and the Q1 gate.

`drc.rpt` reports 0 violations and 0 unconnected pads. `erc.rpt` reports 0 errors and 0 warnings.

Notebook 12 draws each copper layer on the same axes. Notebook 13 plays the saved placement and routing steps. The live router window was not recorded.

```{figure} images/01_kicad_schematic.png
:class: clickable-figure

KiCad schematic of the surge stopper.
```

```{figure} images/12_pcb_top.png
:class: clickable-figure

Top of the 70 mm × 50 mm board.
```

```{figure} images/12_pcb_iso.png
:class: clickable-figure

Isometric view of the same board.
```
