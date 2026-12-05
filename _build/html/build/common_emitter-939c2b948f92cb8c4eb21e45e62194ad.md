# Common-Emitter Amplifier

Created with Grok Build

The supply is 12 V. R1 is 47 kΩ and R2 is 10 kΩ, from the supply to ground, biasing the base. The example's note puts that base near 2.1 V. RE is 1 kΩ, so the emitter current is about 1.4 mA. RC is 4.7 kΩ. CE, 100 µF, bypasses RE for the signal. CIN and COUT are 10 µF, and the load RL is 10 kΩ. The source is 10 mV at 1 kHz. The transistor uses the parameters of a small-signal NPN in the example file (forward beta 200, Early voltage 74 V).

With CE in place, the gain is roughly −(RC in parallel with RL) / r_e. The example states that this comes out near −158 in its simulation, so the 10 mV input appears inverted and near 1.6 V at the load. Remove CE and the emitter resistor comes back into the gain. The same note puts that reduced gain near −3, because RL loads RC and because r_e sits in series with RE.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{figure} images/common-emitter.jpg
:class: clickable-figure

Common-emitter amplifier from the BetterSPICE examples.
```

```{betterspice} u=examples/common-emitter.bsc
:title: Common-emitter amplifier
A 10 mV, 1 kHz input comes out inverted and much larger. Remove CE and the gain collapses.
```

The other examples are on the [Live circuits](live_circuits) page.
