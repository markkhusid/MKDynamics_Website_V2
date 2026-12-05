# 555 Astable, 690 Hz

Created with Grok Build

A 555 timer runs from 9 V. RA is 1 kΩ, RB is 10 kΩ, and the timing capacitor C1 is 100 nF. C1 charges through RA + RB toward 9 V and discharges through RB into the discharge pin. The thresholds are one third and two thirds of the supply, 3 V and 6 V. The frequency of that astable connection is

1.44 / ((RA + 2 × RB) × C1) = 1.44 / ((1 kΩ + 20 kΩ) × 100 nF) ≈ 690 Hz.

The high time is the charge through RA + RB, and the low time is the discharge through RB, so the duty is (RA + RB) / (RA + 2 × RB) ≈ 52%. A 470 Ω resistor feeds a red LED from the output. C2, 10 nF, is the control-pin bypass.

Watch the sawtooth on the timing capacitor and the square wave on the output. A larger C1 slows both.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{betterspice} u=examples/555-astable.bsc
:title: 555 astable, 690 Hz
The timing capacitor saws between 3 V and 6 V. The output is a square wave near 690 Hz, and the LED follows it.
```

The other examples are on the [Live circuits](live_circuits) page.
