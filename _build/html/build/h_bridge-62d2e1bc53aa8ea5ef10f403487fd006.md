# H-Bridge Reversing a DC Motor

Created with Grok Build

The bridge runs from 12 V. M1 and M3 are P-channel MOSFETs on the high side. M2 and M4 are N-channel MOSFETs on the low side. The motor is a series 2 Ω resistor and 1 mH inductor between the two leg outputs.

Each gate is a pulse source with a 20 ms period. One diagonal, M1 with M4, is on for 9.8 ms. After 0.2 ms of dead time the other diagonal, M3 with M2, is on for 9.8 ms. The motor current reverses with that swap. During the dead time the current keeps flowing, through the MOSFET body diodes, back into the supply.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{betterspice} u=examples/h-bridge-motor.bsc
:title: H-bridge reversing a DC motor
One diagonal drives the motor forward, then the other diagonal drives it backward. In the dead time the current returns through the body diodes.
```

The other examples are on the [Live circuits](live_circuits) page.
