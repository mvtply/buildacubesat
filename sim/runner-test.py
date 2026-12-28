#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Tests of run_all.sh and fsw/fsw_orbit.sh with a fake docker: a failed step exits 1 and leaves viewer/data and
results/ as they were, and a run that succeeds replaces them."""

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPHERE = "rf/antenna/s-band-cross-patch/generated/charts/2200/data/farfield_sphere.csv"
FAKE_DOCKER = r'''
import json, os, re, sys

args = sys.argv[2:]
line = " ".join(args)
for key, code in (("FAKE_FAIL", 3), ("FAKE_EMPTY", 0)):
    if os.environ.get(key) and re.search(os.environ[key], line):
        sys.exit(code)
mounts = {}
for flag, value in zip(args, args[1:]):
    if flag == "-v":
        host, inside = value.split(":")[:2]
        mounts[inside] = host
if "bac2u_sim.py" in args:
    out = os.path.join(mounts["/sim"], args[args.index("--out") + 1])
    os.makedirs(out, exist_ok=True)
    tag = os.path.basename(out)
    json.dump({"tag": tag, "args": args[args.index("bac2u_sim.py") + 1:]}, open(os.path.join(out, "summary.json"), "w"))
    print("SIM END", tag)
elif "xcheck.py" in args:
    run = os.path.join(mounts["/sim"], args[args.index("xcheck.py") + 1])
    json.dump({"orbit": args[args.index("xcheck.py") + 2]}, open(os.path.join(run, "xcheck.json"), "w"))
    print("XCHECK END")
elif "export_viewer.py" in args:
    dst = os.path.join(mounts["/sim"], args[args.index("export_viewer.py") + 2])
    os.makedirs(dst, exist_ok=True)
    open(os.path.join(dst, "summary.js"), "w").write("window.BAC={};\n")
    print("EXPORT END")
elif "play" in line:
    sched, run = args[-3:-1]
    work = mounts["/work"]
    n = len(open(os.path.join(work, sched)).read().splitlines())
    os.makedirs(os.path.join(work, run), exist_ok=True)
    with open(os.path.join(work, run, "steps.jsonl"), "w") as f:
        for k in range(1, n + 1):
            f.write(json.dumps({"step": k, "label": "", "host_start": 10.0 * k, "host_end": 10.0 * k + 10.0,
                                "vt_start": 10.0 * (k - 1), "vt_end": 10.0 * k}) + "\n")
    hk = [] if os.environ.get("FAKE_NO_HK") else [
        {"step": k, "vt": 10.0 * k - 5.0, "seq": k, "vbus_mV": 7600, "ibus_mA": 100, "mcu_temp_dC": 250,
         "node_state": 1, "sensor_stale": (0, 2, 8, 24)[(k - 1) % 4]} for k in range(1, n + 1)]
    alerts = [{"step": 1, "vt": 3.0, "alert_type": 0, "rail_id": 2, "measured": 7190, "threshold": 7200}]
    fdir = [{"step": 2, "vt": 13.0, "severity": 1, "subsystem": 32, "error_code": 5, "context": 2 ** 32 - 5}]
    json.dump({"hk": hk, "pwr_alert": alerts, "fdir": fdir}, open(os.path.join(work, run, "decoded.json"), "w"))
else:
    sys.exit("fake docker: unexpected " + line)
'''
TS_COLUMNS = ("t_s", "vt", "uvlo", "p_solar", "p_load", "ld_eps_base", "ld_mcu1", "ld_mcu2", "ld_cm5", "ld_uhf_tx",
              "ld_sband_tx", "temp_C")


def snapshot(*dirs):
    """Every file under dirs with its content."""
    return {str(p): p.read_bytes() for d in dirs if d.exists() for p in sorted(d.rglob("*")) if p.is_file()}


class Runner(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "fake_docker.py").write_text(FAKE_DOCKER)
        docker = bin_dir / "docker"
        docker.write_text('#!/bin/sh\nexec "%s" "%s" "$0" "$@"\n' % (sys.executable, bin_dir / "fake_docker.py"))
        docker.chmod(docker.stat().st_mode | stat.S_IEXEC)
        self.env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ["PATH"])
        for key in ("FAKE_FAIL", "FAKE_EMPTY", "FAKE_NO_HK"):
            self.env.pop(key, None)

    def run_script(self, args, **fake):
        done = subprocess.run(["bash", *map(str, args)], env={**self.env, **fake}, capture_output=True, text=True,
                              timeout=300)
        return done.returncode, done.stdout, done.stderr


class RunAll(Runner):
    def setUp(self):
        super().setUp()
        self.sim = self.tmp / "sim"
        self.sim.mkdir()
        shutil.copy(HERE / "run_all.sh", self.sim)
        sphere = self.tmp / "hw" / SPHERE
        sphere.parent.mkdir(parents=True)
        sphere.write_text("theta_deg,phi_deg,gain_co_dbic\n")
        for name, text in (("results/old.json", "old\n"), ("viewer/data/old.js", "old\n"),
                           ("viewer/data/fsw_eps.js", "fsw\n"), ("build/out/stale-v1-sleep-7d/summary.json", "{}")):
            (self.sim / name).parent.mkdir(parents=True, exist_ok=True)
            (self.sim / name).write_text(text)
        self.env.update(BAC_HARDWARE=str(self.tmp / "hw"), BAC_SIM_CACHE=str(self.tmp / "cache"), BAC_SIM_JOBS="8")
        self.before = snapshot(self.sim / "results", self.sim / "viewer")

    def failed(self, **fake):
        code, out, err = self.run_script([self.sim / "run_all.sh"], **fake)
        self.assertEqual(code, 1, out + err)
        self.assertIn("ALL FAILED", err)
        self.assertNotIn("ALL END", out)
        self.assertEqual(snapshot(self.sim / "results", self.sim / "viewer"), self.before)

    def test_every_docker_run_failing(self):
        self.failed(FAKE_FAIL=".")

    def test_one_scenario_failing(self):
        self.failed(FAKE_FAIL="--out build/out/iss-v1-sleep-60d( |$)")

    def test_a_scenario_without_its_summary(self):
        self.failed(FAKE_EMPTY="--out build/out/sso525-v1-low_power-7d( |$)")

    def test_a_failed_cross_check(self):
        self.failed(FAKE_FAIL="xcheck.py build/out/iss-")

    def test_a_failed_viewer_export(self):
        self.failed(FAKE_FAIL="export_viewer.py")

    def test_a_run_that_succeeds_replaces_the_outputs(self):
        code, out, err = self.run_script([self.sim / "run_all.sh"])
        self.assertEqual(code, 0, out + err)
        self.assertTrue(out.rstrip().endswith("ALL END"), out)
        tags = [line.split()[0] for line in (self.sim / "build/scenarios.txt").read_text().splitlines()]
        self.assertEqual(len(tags), len(set(tags)))
        for tag in tags + ["vizard-sso525"]:
            self.assertEqual(json.loads((self.sim / "results" / (tag + ".json")).read_text())["tag"], tag)
        for orbit in ("sso525", "sso450", "iss"):
            self.assertEqual(json.loads((self.sim / "results" / ("xcheck-%s.json" % orbit)).read_text()),
                             {"orbit": orbit})
        self.assertFalse((self.sim / "results/stale-v1-sleep-7d.json").exists())
        self.assertEqual(sorted(p.name for p in (self.sim / "viewer/data").iterdir()), ["fsw_eps.js", "summary.js"])
        self.assertEqual((self.sim / "viewer/data/fsw_eps.js").read_text(), "fsw\n")


class FswOrbit(Runner):
    def setUp(self):
        super().setUp()
        fsw = self.tmp / "sim/fsw"
        fsw.mkdir(parents=True)
        for name in ("fsw_orbit.sh", "to_schedule.py", "fsw_export.py"):
            shutil.copy(HERE / "fsw" / name, fsw)
        self.run_dir = self.tmp / "out/sso450-v1-current_fw-7d"
        self.run_dir.mkdir(parents=True)
        rows = [",".join(TS_COLUMNS)] + ["%d,7.4,0,0.5,1.0,0.2,0.18,0.15,2.8,0.0,0.0,-5.0" % t for t in range(0, 60, 10)]
        (self.run_dir / "ts.csv").write_text("\n".join(rows) + "\n")
        (self.tmp / "eps.elf").write_bytes(b"\x7fELF")
        for name, text in (("sim/results/fsw-orbit.json", "old\n"), ("sim/viewer/data/fsw_eps.js", "old\n")):
            (self.tmp / name).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp / name).write_text(text)
        stale = self.tmp / "sim/build/fsw-orbit/run"
        stale.mkdir(parents=True)
        (stale / "decoded.json").write_text(json.dumps({"hk": [{"seq": 1}], "pwr_alert": [], "fdir": []}))
        (stale / "steps.jsonl").write_text(json.dumps({"step": 1}) + "\n")
        self.env["RENODE_VERSION"] = "9.9.9"
        self.before = snapshot(self.tmp / "sim/results", self.tmp / "sim/viewer")

    def play(self, **fake):
        return self.run_script([self.tmp / "sim/fsw/fsw_orbit.sh", self.run_dir, "0", "0.01", self.tmp / "eps.elf"],
                               **fake)

    def failed(self, **fake):
        code, out, err = self.play(**fake)
        self.assertEqual(code, 1, out + err)
        self.assertIn("FSW ORBIT FAILED", err)
        self.assertNotIn("FSW ORBIT END", out)
        self.assertEqual(snapshot(self.tmp / "sim/results", self.tmp / "sim/viewer"), self.before)

    def test_a_failed_playback(self):
        self.failed(FAKE_FAIL="eps_sensors.py")

    def test_a_playback_that_leaves_no_output_does_not_export_the_last_run(self):
        self.failed(FAKE_EMPTY="eps_sensors.py")

    def test_a_failed_export(self):
        self.failed(FAKE_NO_HK="1")

    def test_a_run_that_succeeds_replaces_the_outputs(self):
        code, out, err = self.play()
        self.assertEqual(code, 0, out + err)
        self.assertTrue(out.rstrip().endswith("FSW ORBIT END"), out)
        summary = json.loads((self.tmp / "sim/results/fsw-orbit.json").read_text())
        self.assertEqual((summary["renode"], summary["scenario"], summary["steps"]), ("9.9.9", "sso450-v1-current_fw-7d", 4))
        self.assertEqual((summary["hk_complete"], summary["hk_stale"]),
                         (4, {"temperature": 0, "battery": 1, "charger": 0, "3V3 rail": 2, "5V rail": 1}))
        self.assertEqual(summary["sensor_failures"], {"ADS1115 read failed (errno -5)": 1})
        js = (self.tmp / "sim/viewer/data/fsw_eps.js").read_text(encoding="utf-8")
        self.assertTrue(js.startswith("window.BAC=window.BAC||{};window.BAC.fsw="), js[:80])
        self.assertIn('"stale":[0,2,8,24]', js)


if __name__ == "__main__":
    if os.name == "nt":
        print("runner-test: skipped on Windows, the runners need a POSIX shell (the CI runs it)")
        sys.exit(0)
    unittest.main()
