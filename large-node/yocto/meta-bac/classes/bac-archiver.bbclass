# SPDX-License-Identifier: Apache-2.0
#
# The archiver's "patched" packs the source tree alone. This adds the local files of the recipe.

python do_ar_patched:append() {
    import subprocess

    for path in src_patches(d, True):
        if not path.startswith(d.getVar("DL_DIR")):
            subprocess.check_call(["cp", "-r", path, ar_outdir])
}
