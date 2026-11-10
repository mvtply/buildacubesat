# Semtech LR20xx dependency

The `lr20xx/` subset is copied byte-for-byte from Semtech USP commit
`540bba008477a8969e554b8d10dbf90ff6160c8e` (USP v1.2.1, LR20xx driver v2.0.2):

https://github.com/Lora-net/usp/tree/540bba008477a8969e554b8d10dbf90ff6160c8e/smtc_rac_lib/radio_drivers/lr20xx_driver

Nine C translation units provide common/LoRa commands, FIFOs, system commands,
register access, PRAM loading and workarounds. Headers are their dependency
closure plus the driver's PRAM entry-point header. The unmodified PRAM loader
also references the LR20x2 image; the application calls only the LR2021 loader.
Unused functions/data are removed by Zephyr's section garbage collection.

Each imported file is listed in `lr20xx/SHA256SUMS`. Verify with:

```sh
cd third-party/semtech/lr20xx
sha256sum -c SHA256SUMS
```

The Clear BSD notices and upstream `LICENSE.txt` remain intact. Imported code
is **BSD-3-Clause-Clear**, not Apache-2.0; BAC's new adapter/HAL use Apache-2.0.
Clear BSD explicitly does not grant patent rights. Upstream Zephyr acceptance
of this external dependency remains a separate review; this PR makes no claim
of upstream acceptance. The SHA file is generated provenance metadata.

Generic formatting hooks exclude `third-party/` to preserve imported bytes.
When updating, review the new upstream revision, select the dependency closure,
retain notices, regenerate checksums and rerun the driver/service checks.
