# SPDX-License-Identifier: Apache-2.0

# The CM5 needs the rpi/pisp pipeline, new in libcamera 0.5.0; scarthgap's recipe builds 0.4.0.
PV = "0.6.0"
# The v0.6.0 tag.
SRCREV = "3c17d1fbb2bd93f221afee788ebf0d7394032e4d"
SRC_URI:remove = "file://0001-media_device-Add-bool-return-type-to-unlock.patch"

# meta-raspberrypi's scarthgap append asks for rpi/vc4 alone.
PACKAGECONFIG:remove = "raspberrypi"
LIBCAMERA_PIPELINES = "rpi/pisp"
EXTRA_OEMESON:append = " -Dipas=rpi/pisp"
DEPENDS += "libpisp"
