# A Buck Converter, Running Live

Created with Grok Build

This page is a demo of how a BetterSPICE live circuit can sit on mkdynamics.net next to a full explanation. The circuit below is a generic asynchronous buck (12 V in, 5 V out). It is a teaching example, not a copy of the [120 V to 12 V 100 mA buck](../Buck_120V_to_12V_100mA/buck_120V_to_12V_100mA.md) on this site.

```{note}
Before this embed will load on mkdynamics.net, the site Content-Security-Policy `frame-src` list has to include `https://bspicesim.com`. Today it allows only `'self'` and MyBinder. After that change, replace `YOUR_SHARE_PAYLOAD` in the directive below with the text after `#c=` from File → Share link in BetterSPICE. The directive keeps `?embed` on the frame and leaves it off the Open in BetterSPICE link.
```

```{betterspice} YOUR_SHARE_PAYLOAD
:title: BetterSPICE live buck converter
Live BetterSPICE viewer. Use Run / Pause, change a value in the inspector, or press Revert edits to get back the original circuit.
```

## What this circuit is

A buck converter steps a DC input down to a lower DC output by switching an inductor between the input and ground.

| Item | Value | Why it is here |
| --- | --- | --- |
| Input \(V_\mathrm{in}\) | 12 V | A common low-voltage rail, easy to read on the voltage colour scale |
| Output \(V_\mathrm{out}\) | 5 V | Ideal duty cycle \(D = 5/12 \approx 0.42\) |
| Switching frequency | 50 kHz | Slow enough to follow at a 1 ms/s timebase (BetterSPICE key `1`) |
| Inductor \(L\) | 100 µH | Sets the current slope |
| Output capacitor \(C\) | 100 µF | Holds the output up between pulses and sets the ripple |
| Load \(R\) | 10 Ω | About 0.5 A at 5 V, continuous conduction with these values |
| Switch and diode | Ideal switch + diode | Keeps the story on the inductor, not on a particular controller IC |

Ideal continuous-conduction duty cycle:

\[
D = \frac{V_\mathrm{out}}{V_\mathrm{in}} = \frac{5}{12} \approx 0.42
\]

On-interval inductor slope:

\[
\frac{di_L}{dt} = \frac{V_\mathrm{in} - V_\mathrm{out}}{L} = \frac{7\,\mathrm{V}}{100\,\mu\mathrm{H}} = 70\,\mathrm{mA/\mu s}
\]

Off-interval slope:

\[
\frac{di_L}{dt} = \frac{-V_\mathrm{out}}{L} = \frac{-5\,\mathrm{V}}{100\,\mu\mathrm{H}} = -50\,\mathrm{mA/\mu s}
\]

These numbers are for the ideal waveforms. The live view will be close, with diode drop and switch resistance pulling the duty cycle and slopes a little.

## What to watch in the animation

Wires take the colour of their voltage, and the moving dots are current. The live simulation starts when the circuit opens; use Run / Pause and Step if you want to freeze a moment.

### 1. Switch on

The high-side switch closes and ties the switch node (the inductor's left side) up toward 12 V. That wire should go to a high-voltage colour. Current in the inductor ramps up: the dots get denser or faster, and the scope's inductor-current trace rises in a straight ramp. The input is supplying both the load and the energy stored in \(L\).

### 2. Switch off

The switch opens. The inductor current cannot stop, so the switch-node voltage falls and the diode takes over, clamping that node near ground (minus a diode drop). The switch-node colour drops with it. Inductor current now ramps down as energy leaves \(L\) into the output capacitor and the load.

### 3. Inductor current

In continuous conduction the current is a triangle that never reaches zero. The average is the load current, here about 0.5 A. The peak-to-peak ripple is set by the on and off slopes and by the period \(T = 1/50\,\mathrm{kHz} = 20\,\mu\mathrm{s}\):

\[
\Delta i_L \approx \frac{(V_\mathrm{in}-V_\mathrm{out})\,D\,T}{L} \approx 0.58\,\mathrm{A}
\]

If you lower \(L\) or \(f\) in the inspector, the triangle gets taller. If you raise the load resistance a long way, the current can fall to zero each cycle (discontinuous conduction), and the switch-node waveform changes in the off interval.

### 4. Output ripple

The output capacitor smooths the inductor current into a nearly flat 5 V. The leftover is a small sawtooth (plus a bit of capacitor ESR, if the model has it). Probe \(V_\mathrm{out}\) and zoom the scope. In a well-chosen design the ripple is a small fraction of 5 V; this teaching circuit is not sized to a tight millivolt spec.

### 5. Things to try

- Pause, then Step, to walk through one on interval and one off interval.
- Change the duty cycle or the on-time of the switch and watch \(V_\mathrm{out}\) settle to a new value.
- Change \(L\) or \(C\) and watch the current triangle and the output ripple move the other way.
- Use Revert edits, or reload the page, to get the original circuit back. The viewer does not save your changes.

For a real high-voltage design with a controller IC, feedback divider, and Burst Mode at light load, see the [120 V to 12 V 100 mA buck](../Buck_120V_to_12V_100mA/buck_120V_to_12V_100mA.md) and its [design calculations](../Buck_120V_to_12V_100mA/design_calculations.ipynb).

## How to finish this page

1. Build the 12 V to 5 V buck in BetterSPICE (desktop app or [app.bspicesim.com](https://app.bspicesim.com/)). Add probes for \(V_\mathrm{out}\), the switch node, and inductor current. Choose a timebase you can follow (1 ms/s is the app's starting point for switching converters).
2. Use **File → Share link**. Copy the address. It should look like `https://bspicesim.com/view/#c=...`. Nothing is uploaded; the circuit is inside the `#c=` fragment. If the dialog says the link is too long (over about 60,000 characters), use **File → Export interactive HTML** instead and host that `.html` on this site.
3. Paste the `#c=...` payload in place of `YOUR_SHARE_PAYLOAD` on the `{betterspice}` line above. That one value sets the iframe (`https://bspicesim.com/view/?embed#c=...`) and the Open in BetterSPICE link (the same URL without `?embed`).
4. Optional: also save the `.bsc` next to this page and pass a `#u=` URL instead, for example `https://www.mkdynamics.net/.../buck_12v_to_5v.bsc`. The host must send `Access-Control-Allow-Origin` so the viewer on bspicesim.com can fetch the file.
5. Optional still: **File → Export image** (SVG or PNG) of the schematic, for a static figure above the embed and for places that cannot run the viewer.

The embed uses BetterSPICE's official browser viewer. The circuit and this write-up are yours; BetterSPICE itself is licensed separately (AGPL v3 with the Commons Clause).
