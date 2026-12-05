# RC Low-Pass, 1.6 kHz

Created with Grok Build

R1 is 1 kΩ and C1 is 100 nF. The corner is

1 / (2π × 1 kΩ × 100 nF) ≈ 1.6 kHz.

The input is two sines added together: 1 V at 200 Hz, and 0.3 V at 20 kHz. The 200 Hz tone is well below the corner, so it remains on OUT. The 20 kHz tone is more than a decade above the corner, so C1 shunts most of it.

Space runs or pauses. The period key steps one timestep. Click C1 and raise it if you want the corner lower, then press **Revert edits**. Edits in the frame are not saved.

```{figure} images/rc-low-pass.jpg
:class: clickable-figure

RC low-pass from the BetterSPICE examples.
```

```{betterspice} u=examples/rc-low-pass.bsc
:title: RC low-pass, 1.6 kHz
A 200 Hz sine passes. A 20 kHz sine is mostly removed. Change C1 and watch the ripple left on OUT.
```

The other examples are on the [Live circuits](live_circuits) page.
