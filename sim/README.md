# Mission simulation of the 2U

Orbit, attitude, energy, links and thermal behavior of the BAC 2U in [Basilisk](https://avslab.github.io/basilisk/), passes from [Skyfield](https://rhodesmill.org/skyfield/), and the EPS firmware in Renode driven by the simulated orbit. The plan is in [PLAN.md](PLAN.md) and the first round of results in [RESULTS.md](RESULTS.md). The 1U article of the February 2027 TVAC and its prediction are in [TVAC.md](TVAC.md).

| File | What it does |
|---|---|
| `bac2u.json` | The 2U data sheet, with the source of every value and the assumptions marked |
| `model.py` | Energy, policy, link and thermal model, standard library only |
| `bac2u_sim.py` | One scenario in Basilisk, in 10 s steps |
| `run_all.sh` | Every scenario, the Vizard file, the cross-checks, the viewer data and `results/` |
| `xcheck.py` | Eclipses and passes of a run against Skyfield |
| `export_viewer.py` | Viewer data from the runs |
| `viewer/` | Local page with the globe, the attitude in 3D and the charts |
| `fsw/` | The EPS firmware in the loop of an orbit |
| `tools/` | Orbit statistics and Renode speed, for the plan |
| `results/` | Summary of every scenario, the cross-checks and the firmware run |
| `model-test.py` | Tests of the model, run as a pre-commit hook |
| `runner-test.py` | Tests of `run_all.sh` and `fsw/fsw_orbit.sh` with a fake docker, run as a pre-commit hook |
| `network.py` | Lumped thermal network of nodes, boundaries and links, standard library only |
| `tvac.json` | The 1U TVAC article as such a network, with the source of every value and the assumptions marked |
| `tvac.py` | The chamber runs of C1 and C2 and the prediction with its ranges, in `results/tvac-prediction.json` |
| `tvac-test.py` | Tests of the network and of the chamber scenario, run as a pre-commit hook |

## Run

The scenarios run in a Docker image with Basilisk and Skyfield. They read the gain sphere of the S band patch from a bac-hardware checkout, next to this repository by default.

```bash
docker build -t bac-sim:local sim
BAC_HARDWARE=../bac-hardware sim/run_all.sh
```

A 7 day scenario takes 2 to 4 min and a 60 day season 20 to 35 min, depending on the machine, so the 39 scenarios and the 81 study runs take one to two hours, six to eight at a time (`BAC_SIM_JOBS`). A 60 day season holds every row in memory and reaches about 3 GB, so eight of them at once need about 24 GB. The runs with the battery heater of `bac2u.json` (`bac2u_sim.py --heater`) carry `heater` in their name.

The study runs carry a label in the viewer. They take another finish of `bac2u.json` (`--finish`), another coupling of the pack, plan A with a payload duty cycle (`--cm5-duty` and the conductance `thermal.cm5_path.to_pack_W_K`), or the hot side on the `iss_hot` orbit with the CM5 at 6.7 W. Another 28 sweep the conductance of the joint between the split heat sink and the EPS bay (`thermal.heatsink`) on the cold and the hot side, with the CM5 carrier mounted as RD-20 has it and insulated, and another 22 the conductance of the cradles between the pack and the heat sink, with that joint at 0.1 W/K and the carrier insulated. `--set KEY=VALUE` changes one value of `bac2u.json` for a run, and the summary lists what it changed. `BAC_SIM_CACHE`, `~/.cache/bac-sim` by default, keeps the SPICE kernels and the Skyfield ephemeris the first run downloads. The outputs go to `sim/build/out`, with every 10 s row of a scenario in its `ts.csv`. Every run starts from an empty `sim/build/out`, and if a scenario, the Vizard run, a cross-check or the viewer export fails, `run_all.sh` exits with 1 before `viewer/data` and `results/` change.

## View

`run_all.sh` writes the viewer data to `sim/viewer/data/`, about 90 MB and not in git. Then serve the folder and open the page:

```bash
cd sim/viewer && python3 -m http.server 8765
# http://127.0.0.1:8765/index.html
```

On Windows `viewer/open.cmd` does both. The page loads CesiumJS and Three.js from jsDelivr. Opened straight from disk, the browser blocks the Cesium workers and the globe does not show.

`sim/build/out/vizard-sso450/bac2u_sso450.bin` opens in Vizard, the 3D viewer of Basilisk.

## The EPS firmware in the loop

`fsw/fsw_orbit.sh` turns a window of a run into a schedule, plays it with `small-node/renode/tools/eps_sensors.py play` in the e2e image, and writes the firmware section of the viewer and `results/fsw-orbit.json`:

```bash
RENODE_VERSION=1.17.1 sim/fsw/fsw_orbit.sh sim/build/out/sso450-v1-current_fw-7d 9.1 1.2 \
    small-node/app/build_eps_node/zephyr/zephyr.elf path/to/renode-1.17.1
```

If the schedule, the playback or the export fails, it exits with 1 and leaves the firmware section and `results/fsw-orbit.json` as they were. It runs at wall clock pace, so 1.2 h of orbit takes 1.2 h. The Renode 1.16.1 of the e2e image slows down after about 75 s of uptime with the sensor models, so this run takes a Renode 1.17.1 portable package as its last argument ([RESULTS.md](RESULTS.md)).
