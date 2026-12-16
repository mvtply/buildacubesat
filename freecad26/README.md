# FreeCAD Files

Written by the generator in `generator/` with FreeCAD 26.3. Open them in FreeCAD 26.3 or later; to change a part, change its script and build again – edits made here are overwritten.

## Layout

| Path | Contents | In git |
| :-- | :-- | :-- |
| `<part>/bac-<part>-<variant>-<vNrM>.FCStd` | One file per variant, finished sizes, coloured by material | yes (LFS) |
| `<part>/releases/<vNrM>.md` | Release summary: the text of the Codeberg release and the source of the docs page | yes |
| `<part>/releases/<vNrM>/artifacts/` | Exactly the files attached to the Codeberg release: STEP, drawings, 3MF/STL, render, ordering instructions | no |
| `<part>/releases/<vNrM>/dfm-report.md`, `sha256sums` | Manufacturability report and checksums of the artifacts | no |
| `<part>/deviation.md` | Deviations from the Fusion 360 originals | no |
| `assembly-<config>/bac-<config>-…assembly.FCStd` | Assembly of links to the part files and to `../boards/` | yes (LFS) |
| `assembly-<config>/report.md` | Checks, masses and screws of the assembly | yes |
| `assembly-<config>/*.step` | Assembly as one STEP | no |
| `boards/` | Board STEPs and FreeCAD files from the bac-hardware releases, from `generator/tools/fetch_boards.py` | no |

`<part>` is the part's release tag without its version, e.g. `rail` for `rail-v3r1`.

## Building

From the repository root:

```
freecadcmd generator/tools/fetch_boards.py                  # board models into freecad26/boards/ (full assemblies only)
PART=rail freecadcmd generator/build.py                     # part files
PART=assembly CONFIG=all freecadcmd generator/build.py      # assemblies
PART=rail freecadcmd generator/release.py                   # release files
```

Colours, drawings and assembly STEPs start the FreeCAD GUI offscreen.
