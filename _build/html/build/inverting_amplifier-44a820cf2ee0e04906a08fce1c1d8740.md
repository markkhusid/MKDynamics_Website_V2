# Inverting Amplifier, Gain −10

Created with Grok Build

RIN is 1 kΩ and RF is 10 kΩ, so the ideal closed-loop gain is −RF / RIN = −10. The source is 0.5 V at 1 kHz, and the load is 10 kΩ. The output is a 5 V sine, upside down.

The sheet does not draw supply sources. The amplifier is BetterSPICE's behavioral op-amp: open-loop gain 200 000, gain-bandwidth 3 MHz, slew rate 13 V/µs, 1.5 V of headroom, and 50 Ω of output resistance. The inverting input is a virtual ground. Probe it. It stays near 0 V while the output swings.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{figure} images/inverting-amplifier.jpg
:class: clickable-figure

Inverting amplifier from the BetterSPICE examples.
```

```{betterspice} u=examples/inverting-amplifier.bsc
:title: Inverting amplifier, gain −10
A 0.5 V sine comes out as 5 V, inverted. The inverting input stays near 0 V.
```

The other examples are on the [Live circuits](live_circuits) page.
