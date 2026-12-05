# A Buck Converter, Running Live

Created with Grok Build

This page plays the BetterSPICE example *Buck converter, 12 V to 5 V, 1 A*. The frame is their browser viewer, loaded with that example. This site does not host the simulator.

It is not the [120 V to 12 V, 100 mA LTC3639 design](../Buck_120V_to_12V_100mA/buck_120V_to_12V_100mA) and not the [50 V to 12 V, 5 A LTC3891 design](../Buck_50V_to_12V_5A/buck_50V_to_12V_5A). Those pages keep their LTspice drawings.

## The circuit

The example file sets these parts:

| Part | Value |
| --- | --- |
| V1 | 12 V DC |
| VG1 | 0 V to 10 V pulse, period 10 µs, width 4.35 µs, 20 ns edges |
| M1 | N-channel MOSFET, gate from VG1 |
| D1 | Diode, 60 V breakdown in the example model |
| L1 | 47 µH, 30 mΩ DCR |
| C1 | 100 µF, 30 mΩ ESR |
| RL | 5 Ω |

The pulse is 4.35 µs of each 10 µs, so the duty is 0.435 and the switching frequency is 100 kHz. An ideal buck at that duty would make 0.435 × 12 V = 5.22 V. The diode drop is why the duty sits above 5/12, and the example states that L1 and C1 average the chopped input to 5 V. At 5 V the 5 Ω load draws 1 A, which is the current in the example's name.

While M1 is on, the inductor sees about 12 V − 5 V. Over 4.35 µs that is

(12 − 5) × 4.35 µs / 47 µH ≈ 0.65 A.

The example's own note says the inductor current is a triangle of about 0.6 A peak-to-peak, centered near 1 A. While M1 is off, that current moves to D1.

A first estimate of the output ripple, using 0.65 A, is the capacitor term plus the ESR term:

0.65 A / (8 × 100 kHz × 100 µF) ≈ 8 mV

0.65 A × 30 mΩ ≈ 20 mV

The scope in the frame is the measurement. Those two lines leave out the MOSFET drop, the diode drop, and L1's DCR.

## What to watch

M1 chops the 12 V rail at the switch node. The switch node sits near 12 V while the MOSFET is on and near a diode drop below ground while it is off. L1's current rises and falls as a triangle. C1 holds VOUT near 5 V, with a small ripple at 100 kHz.

Space runs or pauses. The period key steps one timestep. Click a part to change a value. **Revert edits** reloads the circuit the link opened. Edits in the frame are not saved.

```{betterspice} u=examples/buck-12v-to-5v.bsc
:title: Buck converter, 12 V to 5 V
M1 chops 12 V at 100 kHz. L1 and C1 average that pulse to about 5 V at 1 A. The inductor current is the triangle.
```

Try a longer on-time, a larger L1, or a smaller C1, then press **Revert edits**. The other live examples are on the [Live circuits](../../../Live_Circuits/live_circuits) page. BetterSPICE documents this viewer at [bspicesim.com/try](https://bspicesim.com/try). The engine stays on their site. Its license is [AGPL v3 with the Commons Clause](https://bspicesim.com/license).
