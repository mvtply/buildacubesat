# Generated 2026-09-28 with bac-antenna-optimizer bac-antenna-optimizer-v0.7.2 (design date 2026-09-23)

Everything in this tree is produced by `bac-antenna report antenna.toml`; edit `design/`, `templates/` or `sim/runs/` and rerun.

## What was produced
- drawings/2200: 7 files
- charts/2200 from `sim/runs/ref-2200`: s11.svg, smith.svg, gain_ar_vs_f.svg, pattern_cuts.svg, pattern_3d.webp, efield_e_gap.webp, efield_e_top.webp, efield_e_xz.webp, summary.md, data/
- drawings/2400: 7 files
- charts/2400 from `sim/runs/ref-2400`: s11.svg, smith.svg, gain_ar_vs_f.svg, pattern_cuts.svg, pattern_3d.webp, efield_e_gap.webp, efield_e_top.webp, efield_e_xz.webp, summary.md, data/
- boards: ground_board.kicad_pcb, patch_board_2200.kicad_pcb, patch_board_2400.kicad_pcb
- README.md from templates/README.md
- docs/simulation.md from templates/simulation.md

## To update

```bash
# 1. new or changed runs: copy the run directories into sim/runs/ (the .gitignore drops the field data)
# 2. regenerate, from this folder:
uv run --project ../../../../bac-utils/tools/bac-antenna-optimizer --extra report bac-antenna report antenna.toml
```
