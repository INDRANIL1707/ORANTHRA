# ORANTHRA Eyewear Evidence, Toolchain and Release State

## Local authoring environment
Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8, pytest 9.0.2, jsonschema 4.26.0, nbformat 5.10.4, trimesh 4.11.2, VTK 9.6.2 and OpenSCAD 2021.01.

## Available local verification
- 26 Python tests pass.
- Five JSON Schema Draft 2020-12 schemas validate; four dataset manifest instances validate.
- Four notebooks execute successfully; executed copies are stored in build/.
- OpenSCAD compiles the parametric eyewear concept with no warnings.
- STL mesh is watertight: 8,163 vertices, 16,290 triangles; GLB export is generated.
- A geometry dimension SVG and four render-review PNGs are present.
- SHA-256 provenance for legacy assets and current geometry is recorded.

## Not available / not executed here
Blender, FreeCAD, Lean/Lake, ngspice, Icarus Verilog, Verilator, Gmsh, commercial Zemax/CODE V, COMSOL, Ansys and Lumerical were not available or licensed. No RCWA/FDTD, commercial ray prescription, FEM/CFD, RTL, formal Lean compile, Blender render, HIL, P0 physical optical measurement, human study or eye-safety qualification is claimed.

## Recommended cloud sequence
1. Run the Python package/tests and notebook execution under the deployment Python matrix.
2. Build the STEP/reference and parametric OpenSCAD envelope; inspect/reconstruct with FreeCAD; generate assembly and tolerance model.
3. Open Blender scene script, assign physically plausible materials/lighting and export technical views.
4. Use ray-tracing for freeform relay/pupil mapping; RCWA/FMM for candidate periodic couplers; FDTD for justified finite nanostructures; record solver mesh/convergence and material dispersion.
5. Use FEM/CFD for frame, hinge, thermal/contact and battery/source/SoC heat cases; correlate with instrumented bench measurements.
6. Compile Lean source and review theorem assumptions; later verify hardware interlock RTL with formal/simulation tools.
7. Execute P0 measurement plan before any P1 hardware freeze.

A source script or solver input is not evidence that the corresponding engine was run. Keep all statuses explicit and tied to an exact source commit.