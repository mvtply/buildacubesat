# SPDX-License-Identifier: Apache-2.0

# The CM5 needs the rpi/pisp pipeline, new in libcamera 0.5.0; scarthgap's recipe builds 0.4.0.
PV = "0.6.0+rpt20251202"
# Raspberry Pi's fork, which matches the CFE entity names of Raspberry Pi's 6.6 kernel.
SRC_URI = "git://github.com/raspberrypi/libcamera.git;protocol=https;nobranch=1"
# The v0.6.0+rpt20251202 tag.
SRCREV = "f0e40f1c50bd0afe65727d6e407d0dcb42666ada"

# meta-raspberrypi's scarthgap append asks for rpi/vc4 alone.
PACKAGECONFIG:remove = "raspberrypi"
LIBCAMERA_PIPELINES = "rpi/pisp"
EXTRA_OEMESON:append = " -Dipas=rpi/pisp"
DEPENDS += "libpisp"
