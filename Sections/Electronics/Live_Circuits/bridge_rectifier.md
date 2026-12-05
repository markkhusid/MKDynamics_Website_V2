# Bridge Rectifier with a Reservoir Capacitor

Created with Grok Build

The source is 17 V peak at 50 Hz, and it floats. Four diodes form the bridge. In the example each diode is a 1N4007-class model, with breakdown set to 1000 V. D3 and D4 tie the negative side of the load to ground. C1 is 1000 µF and the load is 330 Ω.

Two charging pulses arrive each mains cycle. The example states the result as about 15 V DC, with about half the ripple of a half-wave rectifier into the same capacitor and load. A heavier load, a smaller resistor, deepens the droop between peaks.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{betterspice} u=examples/bridge-rectifier-filtered.bsc
:title: Bridge rectifier with reservoir capacitor
Four diodes and 1000 µF turn 50 Hz AC into about 15 V DC. Change the load and watch the ripple.
```

The other examples are on the [Live circuits](live_circuits) page.
