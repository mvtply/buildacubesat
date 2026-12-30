# Small Node Unit Tests

Host tests for the EPS firmware, run on `native_sim`. This is the harness
issue #129 asked for: before it, nothing about the small node could be
asserted except that it compiled, or that a person watched a board.

## Running

```sh
west build -b native_sim/native/64 small-node/tests/power --build-dir build-ztest --pristine
./build-ztest/zephyr/zephyr.exe
```

The binary exits 0 when the suite passes and 1 when it fails, so a caller
checks the status and does not parse the log. Verified both ways: a green run
exits 0, and a run against deliberately broken firmware exits 1 while printing
`PROJECT EXECUTION FAILED`.

`twister` also works and is the better choice once there is more than one
suite, since it discovers them from `testcase.yaml` and runs them in parallel:

```sh
zephyr/scripts/twister -T small-node/tests --platform native_sim/native/64
```

### The 64 Bit Variant Is Not Optional Here

Plain `-b native_sim` builds 32 bit (`-m32`), which needs gcc multilib with
32 bit libasan and libubsan. The project build container does not have them,
and the build fails in `stdint.h` before reaching any test. Use
`native_sim/native/64` until the container gains multilib.

This matters again for the sanitizers: on 64 bit with gcc, Zephyr's
`asan_hacks.c` turns off LeakSanitizer's exit-time check, so leaks are only
reported if `ASAN_OPTIONS` puts it back. See the sanitizer section when it
lands.

## Coverage

`scripts/coverage.sh small` builds every suite under `small-node/tests/` on
`native_sim` with coverage, runs it, has gcovr summarise `small-node/app/src/`
and checks the result against the ceilings. For one suite by hand:

```sh
west build -b native_sim/native/64 small-node/tests/power --build-dir build-cov --pristine \
    -- -DCONFIG_COVERAGE=y
./build-cov/zephyr/zephyr.exe
gcovr --root . --filter small-node/app/src/ --print-summary --txt build-cov
```

`CONFIG_COVERAGE=y` is the whole switch: on `native_sim` Zephyr selects the
host gcov mode, and `CONFIG_COVERAGE_GCOV` is the serial dump variant for
hardware targets, which `native_sim` cannot select.

Read the result as coverage of the code the suites link, not of the firmware.
Only files a suite pulls in emit counters, so the number moves when a suite is
added and says nothing about modules that have none yet. A percentage over the
whole tree would be the wrong measure here, for the reason in the next section.

### The Ceiling

Each measured source file has a ceiling on its uncovered lines in
`coverage.toml` next to this README. `scripts/check-coverage.py` reads the
ceilings as they are on `origin/main`, so a change cannot pass by raising its
own ceiling. It reports a file over its ceiling, a file under it, whose ceiling
the same change should lower, and a file with no ceiling yet. The limit is a
count and not a percentage: deleting covered lines lowers a percentage although
no test was lost, while the count changes only with the untested lines
themselves. The percentage is printed beside the count for reading, and branch
figures for information. Headers stay out of the ceilings, since an inline
function that no suite calls would trip one. A file over its ceiling is a
warning for now, and `--strict` makes it a failure once the CI runner has been
stable for a while.

### What the Number Does and Does Not Cover

Covered by the suites: the rail to GPIO mapping and the state bitfield in
`power.c`, with the bits the switched rails take from `roci_pwr_rail_en_bit`,
and the raw to millivolt conversions in `ads1115.c` (`power/`); the CSP bring-up
in `csp_setup.c` over the `native_sim` CAN loopback, and `roci_csp_send`, which
passes a unicast to the bus and refuses a broadcast (`csp/`); the bounded
frame send of `roci_csp_can.c`, against a fake CAN controller that completes a
frame only when the test completes it (`csp_can/`); and the rail recovery of
`eps_node.c`, with what SAFE does to the 5 V rail and to EPS_OK in both roles of
the CM5, against a regulator module that the test breaks, and its failover when
the fake CAN controller reports a BUS_OFF (`eps_safe/`).

Testable but not covered yet, each worth its own suite: the parameter table
lookup in `param.c`, `clamp_status` and the target-node guard in `command.c`,
the clamping in `hk.c`, the error paths of the CSP
bring-up in `csp_setup.c`, and the
rail without an enable line in `roci_pwr_rail_en_bit`, which a table test over
every rail reaches.

Outside unit test scope on purpose, covered by the Renode suites and the bench
procedures instead: thread bodies that block forever on `csp_accept` or
`k_sleep`, and driver glue that only means something against real silicon such
as the transceiver standby lines, which the Zephyr CAN driver owns, and the
watchdog kick.

## Layout

```
small-node/tests/
  common/eps_emul.overlay   the EPS board's node labels, on native_sim
  csp/                      CSP send path, over the native_sim CAN loopback
  csp_can/                  bounded CAN frame send, against zephyr,fake-can
  eps_safe/                 rail recovery, SAFE and the CAN failover, for both roles of the CM5
  power/                    power service and ADS1115 conversion
```

Each suite is a normal Zephyr application with `CONFIG_ZTEST=y`, not a
`type: unit` host binary. The unit flavour has no kernel, and every file in
this firmware uses `k_mutex`, `atomic_*`, `LOG_MODULE_REGISTER` or
`DEVICE_DT_GET`, so using it would mean writing a fake kernel first.

Suites compile the firmware sources from where they live. Nothing is copied
or reimplemented: a test against a copy tests the copy.

Each suite also repeats the application's warning set. A test build more
permissive than the firmware build hides exactly the class of defect the
firmware build would have caught, and then the test suite is the reason it
shipped.

## The Overlay

`common/eps_emul.overlay` recreates every `gpio-keys` and `gpio-leds` node
label the firmware resolves with `GPIO_DT_SPEC_GET`, against `native_sim`'s
`gpio_emul` controller.

Two things survive the move and one does not. The node label survives, so the
firmware resolves the same name. The active level survives, and that is the
important one. The pin numbers cannot: `gpio_emul` is a single 32 pin
controller while the board spreads these across GPIOA, GPIOB and GPIOC and
reuses numbers between ports.

Keeping the active level is what makes polarity testable.
`gpio_emul_output_get` returns the physical level, while the firmware writes
through `gpio_pin_set_dt`, which applies the inversion first. So a line the
firmware drives "on" reads back as whatever the hardware would actually see,
and writing it the wrong way round fails here rather than on a scope.

Every label here is active high because every one is active high in
`eps_stm32f405.dts`; the board's only active low GPIOs are the two CAN
transceiver shutdown lines, which no suite drives. A flag that changes there
has to change here too.

`gpio_emul` refuses to drive a pin that is not configured as an input, and on
hardware it is `bac_power_rails_up` that configures the PGOOD lines. Suites
configure them in their `before` hook so each test stands on its own, and
`eps_safe/` once in its setup, because its node runs through all its tests.

## What the Sensors Do Here

No `emul` backend is registered against the ADS1115 node. The emulated I2C
controller answers `-EIO` for an unclaimed address, which is the sensor-absent
path, and that is the one worth exercising by default: it is what the firmware
meets when a part is unpopulated or a bus is down.

A suite that needs real conversions registers an `emul` of its own. The
controller itself still has to be built (`CONFIG_EMUL`, `CONFIG_I2C_EMUL`),
because the ADS1115 driver takes a build-time device reference to its bus and
the link fails without it.

## Writing a Suite

Assert the things the bench cannot report back. A rail mapped to the wrong
pin, a charger standby driven the wrong way round, or a divider ratio off by a
percent all produce a board that powers up and telemetry that looks plausible.
A scope shows a pin moving; it does not show that the pin that moved was the
one the operator asked for.

Then prove the test can fail. Break the firmware on a throwaway branch, watch
it go red, and revert. A test nobody has seen fail is decoration, and this
suite was checked that way: swapping the 5V and 3V3 rail cases, inverting the
charger standby, and changing the divider numerator from 6625 to 6600 turned
four tests red, each one the test written for that defect.

## Radio transport tests

- `radio_input_fault`: a fake GPIO returns actual `-EIO`/`-EWOULDBLOCK` read
  failures through the GPIO API. The real service must not call the LoRa send
  backend before permission is established; the opt-in latch variant checks
  its existing post-release behavior too.
- `radio_link`: standalone CMake/CTest cases for framing, fragments, retries,
  loss, duplicates, queues, CRC, ordering, reset/sequence failure and host RPC
  acknowledgement. Runs under ASan/UBSan on Linux through the E2E unit hook.
- `radio_forward_runtime`: the real worker and CSP socket setup with fake radio
  operations. A TX longer than the retry interval must still enter RX before
  another attempt, using the configured finite receive window.
- `radio_forward`: Renode-only ground modem fixture using the real service,
  driver and Semtech library. The spacecraft uses `small-node/app` with
  `radio_forward.conf`; `space.conf` only supplies synthetic simulation options.

The full shared-CAN/GDS harness lives under `tests/e2e/radio`; see its README.
