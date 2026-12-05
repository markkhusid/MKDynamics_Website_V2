# LED Chaser, 555 and CD4017

Created with Grok Build

A 555 astable clocks a CD4017 decade counter from a 9 V supply. The 555 uses R1A = 1 kΩ, R2A = 100 kΩ, and CA = 1 µF:

1.44 / ((1 kΩ + 2 × 100 kΩ) × 1 µF) ≈ 7 Hz.

CCA, 10 nF, bypasses the control pin. The counter holds one output high and walks that high from Q0 through Q9. Each output has a 680 Ω resistor and an LED, so ten lamps light one after another. The example notes that tying Q6 back to RESET shortens the chase to six lamps.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{figure} images/led-chaser-555-cd4017.jpg
:class: clickable-figure

LED chaser from the BetterSPICE examples.
```

```{betterspice} u=examples/led-chaser-555-cd4017.bsc
:title: LED chaser, 555 and CD4017
The 555 clocks the counter at about 7 Hz. One LED is lit, and the lit lamp walks down the row.
```

The other examples are on the [Live circuits](live_circuits) page.
