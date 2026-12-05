# Class-AB Push-Pull Output

Created with Grok Build

The rails are +12 V and −12 V. An 8 V, 1 kHz source is coupled in through 100 µF. R1 and R2, each 1 kΩ, bias two diodes. Those diodes hold the NPN and PNP bases about 1.2 V apart, so both transistors conduct a little at the zero crossing. The load is 8 Ω.

Q1 sources current on the positive half, and Q2 sinks it on the negative half. The standing current through the diodes is what fills the notch a class-B stage would show. The example's note says to short D1 and D2 to watch that notch appear.

The NPN uses beta 200 and an Early voltage of 74 V. The PNP uses beta 180 and an Early voltage of 18.7 V.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{betterspice} u=examples/class-ab-push-pull.bsc
:title: Class-AB push-pull output stage
Q1 and Q2 share an 8 Ω load. The two diodes keep a little current flowing at the zero crossing.
```

The other examples are on the [Live circuits](live_circuits) page.
