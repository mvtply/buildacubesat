# SPDX-License-Identifier: Apache-2.0
#
# A build that goes out to others. In local.conf: require conf/bac-release.inc

BAC_DEV_IMAGE = "0"

# Sources of the copyleft packages, in deploy/sources: as fetched, with the patches and the recipe.
INHERIT += "archiver bac-archiver"
# "original" skips a shallow clone and a file name with an @, without a word. "patched" packs the source tree.
ARCHIVER_MODE[src] = "${@'patched' if d.getVar('BB_GIT_SHALLOW') == '1' or '@' in d.getVar('SRC_URI') else 'original'}"
ARCHIVER_MODE[recipe] = "1"
COPYLEFT_RECIPE_TYPES = "target"
COPYLEFT_LICENSE_INCLUDE = "GPL* LGPL* AGPL* MPL*"
# Its source holds firmware of many vendors that is not in the image. The GPL files in it are plain text.
COPYLEFT_PN_EXCLUDE = "linux-firmware-rpidistro"
# The .git of a clone has the name, the email and the paths of the builder.
TAR_OPTIONS = "--exclude=.git --owner=0 --group=0"
do_ar_original[exports] = "TAR_OPTIONS"
do_ar_patched[exports] = "TAR_OPTIONS"
do_ar_recipe[exports] = "TAR_OPTIONS"

# License texts of every package, in the image under /usr/share/common-licenses.
COPY_LIC_MANIFEST = "1"
COPY_LIC_DIRS = "1"
