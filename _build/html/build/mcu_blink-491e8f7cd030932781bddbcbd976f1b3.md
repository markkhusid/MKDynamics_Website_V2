# Microcontroller Blink

Created with Grok Build

The supply is 3.3 V. A microcontroller part runs the program stored on the part. R1 is 330 Ω in series with a red LED. The example states the LED current as about 4 mA.

The program on the part is:

```
pin LED out

loop
  LED toggle
  wait 500ms
end
```

The LED pin is declared in that program, and the net LED connects it to R1. The light changes state every half second. Open the code for U1 in the viewer to read the same lines on the part.

Space runs or pauses. The period key steps one timestep. **Revert edits** restores the example. Edits in the frame are not saved.

```{betterspice} u=examples/mcu-blink.bsc
:title: Microcontroller blink
The program toggles the LED pin every 500 ms. R1 sets the LED current.
```

The other examples are on the [Live circuits](live_circuits) page.
