# HOWTO: thermal analysis of a diode of your choice on a KiCad board

Created with Grok Build

This walks through the same workflow used for the Vishay 20TQ045S example in this folder. You pick the diode and the board. KiTherm reads the `.kicad_pcb`, builds a 3D mesh, and solves the steady-state temperatures.

KiTherm v0.4.0 is installed on this computer as a uv tool. `kitherm` is not on PATH, so call it by its full path. On another Windows computer, install it once with uv, then install NumPy, SciPy, and Gmsh into a Python:

```powershell
uv tool install "kitherm @ git+https://github.com/samerps/KiTherm@v0.4.0"
py -m pip install numpy scipy gmsh
```

```powershell
& "$env:USERPROFILE\.local\bin\kitherm.exe" env
```

That command reports whether Python, NumPy, SciPy, Gmsh, and the solver are found. KiCad 10 is installed, and its 3D model libraries are what KiTherm uses for the part shapes.

## 1. Choose the diode

From the datasheet, write down:

- the package, and whether it is surface mount
- the average forward current rating
- the forward voltage, or the power-loss curve, at the current you care about
- the junction-to-case thermal resistance, if the datasheet gives one
- the maximum junction temperature

The dissipation is the power you will enter in KiTherm. For a diode conducting DC, a reasonable estimate is the forward voltage times the current, or the loss read from the datasheet's power curve. Say which current you used. A bare board in still air may not be able to shed the loss at the full rated current, which is why the example here was run at 1.4 W, about 5 A, rather than at 20 A.

## 2. Put the diode on the board

Use your own KiCad board, or start from the example board `diode_20a.kicad_pcb`.

- Place the diode and give it a reference such as `D1`.
- Use a footprint that has a 3D model, so KiTherm can build the package from the STEP file. The example uses `Package_TO_SOT_SMD:TO-263-2`.
- Connect the pads to nets, and give the diode copper to spread heat into: pours or planes, and thermal vias under an exposed pad or tab if the package has one.
- Fill the zones, and run the design rule check.
- Save the board as a `.kicad_pcb`.

If the board file has no stack-up, set the copper thickness later in KiTherm. The example board had no stack-up, and 2 oz copper (70 µm) was set there on both sides.

## 3. Make a KiTherm project

Open PowerShell in the folder that holds the board.

```powershell
& "$env:USERPROFILE\.local\bin\kitherm.exe" init your_board.kicad_pcb
```

This writes `your_board.thermal.json` next to the board.

Add the diode as a heat source, with its power in watts:

```powershell
& "$env:USERPROFILE\.local\bin\kitherm.exe" sources your_board.thermal.json add D1 --power 1.4
```

Replace `D1` with your diode's reference, and `1.4` with your dissipation.

## 4. Set up the model

The browser interface is the easiest way to finish the setup:

```powershell
& "$env:USERPROFILE\.local\bin\kitherm.exe" your_board.kicad_pcb
```

It opens `http://127.0.0.1:8765/` on this computer only. Work down the steps on the left:

1. **Board.** Open the `.kicad_pcb`, or the `.thermal.json` project. Check the copper layers. If the copper weight is not in the board file, override the copper thickness here.
2. **Heat sources.** Click the diode, or type its reference and click Add. Set its power in watts. For a packaged surface-mount diode, the exposed-pad or SMD package type is the usual choice, with contact on the pads only.
3. **Part models.** If the footprint has a STEP model, switch the diode to its 3D model. Mark the moulded body as the solid that makes heat, and the leads and tab as solids that carry heat. KiTherm suggests these roles. In the example, the body used an effective conductivity of 20 W/m·K and the lead frame 260 W/m·K.
4. **Materials and geometry.** Check copper and dielectric conductivity, and that zones, tracks, and vias are included.
5. **Vias.** Leave the via model on Auto unless you have a reason to change it.
6. **Boundary conditions.** Surfaces are insulated until you assign a condition. For a board sitting in still air, use convection to the ambient temperature, and include radiation if you want it. The example used 25 °C ambient, emissivity 0.9, h = 16.09 W/m²K on upward-facing surfaces and edges, and h = 8.05 W/m²K on downward-facing surfaces. A fixed-temperature boundary is the other common choice, for a cold plate or a heatsink.
7. **Mesh.** Leave the default sizes for a first run, then build the mesh.
8. **Solve.** Choose a general solve, name the case, and click Run.
9. **Results.** Read the diode's maximum temperature, its rise above the reference temperature, and its thermal resistance. Look at the top and bottom temperature maps and a section through the diode.

The project file is saved as you change these settings.

## 5. Run it from the command line

After the project is set up:

```powershell
& "$env:USERPROFILE\.local\bin\kitherm.exe" check your_board.thermal.json
& "$env:USERPROFILE\.local\bin\kitherm.exe" run your_board.thermal.json --case baseline
```

`run` builds the mesh if needed, solves, and writes the results. Use the case name you chose in the Solve step. The results land in `thermal_sim\<case>\results.json`, next to the project.

## 6. Read the result

In `results.json`:

- `sources[0].T_max_C` is the hottest point of the diode package
- `sources[0].rise_K` is that temperature minus the reference temperature
- `sources[0].rth_K_per_W` is the thermal resistance from the package to the surroundings
- `T_min_C` is the coldest point of the model

KiTherm models the package, not the die. If you want a junction estimate, add the datasheet junction-to-case resistance times the power to the temperature of the tab or case. That estimate is your calculation, not a KiTherm output.

To check the mesh, rerun with smaller element sizes. In the example, halving the mesh sizes moved the package peak by about 0.05 K.

## 7. Free the disk space afterwards

A solved case writes large mesh files. KiTherm's **Clean up…** on the Mesh and Solve steps lists what can be deleted and keeps the small result files. From the command line:

```powershell
& "$env:USERPROFILE\.local\bin\kitherm.exe" clean your_board.thermal.json
```

Everything it removes can be made again by meshing and solving. The temperature maps cannot be redrawn until the mesh is rebuilt.

## Example in this folder

- `diode_20a.kicad_pcb`: the 20TQ045S on a 50 × 40 mm, 2-layer board
- `diode_20a.thermal.json`: the KiTherm project for that board
- `make_board.py`: builds the example board with KiCad's Python
- `setup_project.py`: writes the example's package model, copper thickness, and still-air boundaries
- `KiTherm_20A_SMD_Diode_thermal.ipynb`: the saved results and plots
