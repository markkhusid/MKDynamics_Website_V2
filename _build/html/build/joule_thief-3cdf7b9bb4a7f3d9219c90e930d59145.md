# Joule Thief

Created with Grok Build

The supply is a single 1.2 V cell. T1 is a 1:1 transformer, 1 mH on the primary, coupling 0.98. R1 is 1 kΩ into the base of an NPN with the same small-signal parameters as the common-emitter example (beta 200). A white LED is the load.

The base winding turns the transistor on. Current in the collector winding rises until the transistor can no longer hold it, the field collapses, and the collector is kicked above the cell voltage. That pulse lights the LED. The example states the pulses come about every 0.3 ms. A 1.2 V cell alone would not light a white LED. The kick is what does it.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{figure} images/joule-thief.jpg
:class: clickable-figure

Joule thief from the BetterSPICE examples.
```

```{betterspice} u=examples/joule-thief.bsc
:title: Joule thief
One transistor and a two-winding transformer light a white LED from 1.2 V. The collector voltage pulses above the cell.
```

The other examples are on the [Live circuits](live_circuits) page.
