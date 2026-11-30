# Simulation Results

`runs/` holds the result directories copied from the tool's `runs/` (bac-antenna-optimizer in [bac-utils](https://github.com/buildacubesat/bac-utils), tag in `../antenna.toml`), one folder per sweep or reference run, as
`bac-antenna` wrote them (`cp -r runs/* sim/runs/`). The `.gitignore` at the folder root keeps the field data
(`simulation_port*/`, HDF5 dumps) out of the repository; what stays is the summary CSV of each sweep and, per case,
the small result files: `parameters.json`, `overrides.json`, `result.json`, `openems_diagnostics.json`,
`s11_sweep.csv`, `sparams.csv`, `sparams_complex.csv`, `farfield_samples.csv`, `farfield_cuts.csv`,
`farfield_sphere.csv`, `geometry.vtp`.

| folder | plan | content |
|---|---|---|
| `ref-2200`, `ref-2400` | – | reference runs of the two designs with E-field dumps (`simulate --set dump.efield=true`) |
| `freeze` | `design/plans/freeze.toml` | frozen 2200 MHz design, gap and arm corners, FR4 prototype stack, metal posts |
| `through_pin` | `design/plans/through_pin.toml` | pad radius with the through-board pin construction |
| `s2400` | `design/plans/s2400.toml`, `s2400_confirm.toml` | 2400 MHz arm and feed brackets, confirmation |
| `robustness` | `design/plans/robustness.toml`, `hybrid.toml` | 29 tolerance cases on the v1 stack (tool configs of 0.3.x) |
| `beamwidth` | `design/plans/beamwidth.toml` | rejected dielectric-loaded alternative |

`report.py` is a marimo notebook over `../generated/charts/<band>/data/`:

```bash
uvx --with pandas --with altair --with plotly marimo edit sim/report.py
```
