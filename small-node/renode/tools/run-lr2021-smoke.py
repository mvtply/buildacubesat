#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the paired LR2021 test images; validate UART assertions, retain all logs."""

import argparse
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def main():
    small_node = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-root", type=Path,
                        default=small_node.parent / "build/radio-lr2021-smoke")
    parser.add_argument("--renode", default="renode", help="Renode executable")
    parser.add_argument("--platform", type=Path,
                        help="Override the MicroMod platform (e.g. a local offline SVD setup)")
    parser.add_argument("--rf-en-latch", action="store_true",
                        help="Require latch-enabled images; keep RF_EN low across recovery")
    parser.add_argument("--corrupt", action="store_true",
                        help="Inject corrupted payloads; a working checker must fail")
    parser.add_argument("--timeout", type=int, default=120, help="Wall-clock limit in seconds")
    args = parser.parse_args()
    build = args.build_root.resolve()
    binaries = [build / str(n) / "zephyr/zephyr.elf" for n in (1, 2)]
    for binary in binaries:
        if not binary.is_file():
            parser.error(f"Missing {binary}; build both endpoints as described in BAC-FSW-SUM-002 §7.1")
    output = Path(tempfile.mkdtemp(prefix="run-", dir=build))
    print(f"Logs: {output}", flush=True)
    commands = []
    for n, binary in enumerate(binaries, 1):
        commands += [f'set bin{n} @{binary}', f'set uart{n} "{output / f"node{n}.log"}"']
    commands += [f'set packets "{output / "packets.log"}"',
                 f'set corrupt {str(args.corrupt).lower()}',
                 f'set rfEnAfterDrop {str(not args.rf_en_latch).lower()}']
    if args.platform:
        commands.append(f'set platform @{args.platform.resolve()}')
    commands.append("include @renode/scripts/lr2021-smoke.resc")
    # Keep the generated entry point alongside its logs for manual reproduction.
    scenario = output / "run.resc"
    scenario.write_text("# Generated smoke-test entry point\n" + "\n".join(commands) + "\n")
    log_path = output / "renode.log"
    with log_path.open("w") as log:
        result = subprocess.run(
            [args.renode, "--console", "--plain", "--disable-xwt",
             "-e", f'include @{scenario}', "-e", "quit"],
            cwd=small_node, stdin=subprocess.DEVNULL, stdout=log,
            stderr=subprocess.STDOUT, timeout=args.timeout, check=False)
    simulator_log = log_path.read_text(errors="replace")
    if result.returncode or re.search(r"\[(ERROR|FATAL)\]|There was an error|Unhandled exception",
                                      simulator_log, re.IGNORECASE):
        raise RuntimeError(f"Renode failed; inspect {log_path}")
    failed = False
    for n, expected in ((1, 41), (2, 25)):
        uart = output / f"node{n}.log"
        text = uart.read_text(errors="replace") if uart.exists() else ""
        checks = re.findall(rf"DRIVER {n} (\w+) (PASS|FAIL)", text)
        good = (f"DRIVER_POLICY {n} RF_EN_LATCH={int(args.rf_en_latch)}" in text
                and len(checks) == expected and len(dict(checks)) == expected
                and all(status == "PASS" for _, status in checks)
                and ("end", "PASS") in checks)
        print(f"node{n}: {'PASS' if good else 'FAIL'} ({len(checks)}/{expected} checks)")
        failed |= not good
    if failed:
        raise RuntimeError(f"Guest checks failed or missing; inspect UART logs in {output}")
    print("LR2021 smoke: PASS (66 checks)")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(f"LR2021 smoke: FAIL: {error}", file=sys.stderr)
        sys.exit(1)
