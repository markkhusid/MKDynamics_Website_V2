# Wien-Bridge Oscillator

Created with Grok Build

R1 and R2 are 10 kΩ. C1 and C2 are 16 nF. The series RC and the parallel RC have zero phase shift, and a loss of 3, at

1 / (2π × 10 kΩ × 16 nF) ≈ 1 kHz.

The op-amp is the behavioral model, on ±12 V rails drawn as VP and VN. RG is 10 kΩ. The feedback arm is RF1, 15 kΩ, in series with RF2, 10 kΩ, so the gain before the diodes conduct is

1 + (15 kΩ + 10 kΩ) / 10 kΩ = 3.5.

That is more than the loss of the Wien network, so oscillation grows from the 0.5 V initially stored on C1. D1 and D2 shunt RF2 as the amplitude rises and bring the gain back to 3. The example states a sine of about 3.2 V peak at the output, and about 2.4 V peak at the positive input.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{betterspice} u=examples/wien-bridge.bsc
:title: Wien-bridge oscillator
The sine builds from the charge on C1 and settles near 1 kHz. The two diodes hold the amplitude.
```

The other examples are on the [Live circuits](live_circuits) page.
