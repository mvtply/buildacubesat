# SPDX-License-Identifier: Apache-2.0

# 1.10 builds against libcamera 0.6.0, whose string controls are string_view; scarthgap's recipe builds 1.4.2.
PV = "1.10.1+git${SRCPV}"
# The v1.10.1 tag.
SRCREV = "59fd439cfbbad0575d2a9fffc5719be92f22234c"
SRC_URI:remove = "file://0002-Revert-Support-compressed-pixel-formats-when-saving-.patch"

# The enable_* options are meson features.
PACKAGECONFIG[libav] = "-Denable_libav=enabled,-Denable_libav=disabled,libav"
PACKAGECONFIG[drm] = "-Denable_drm=enabled,-Denable_drm=disabled,libdrm"
PACKAGECONFIG[egl] = "-Denable_egl=enabled,-Denable_egl=disabled,virtual/egl"
PACKAGECONFIG[qt] = "-Denable_qt=enabled,-Denable_qt=disabled,qtbase"
PACKAGECONFIG[opencv] = "-Denable_opencv=enabled,-Denable_opencv=disabled,opencv"
PACKAGECONFIG[tflite] = "-Denable_tflite=enabled,-Denable_tflite=disabled,tensorflow-lite"
EXTRA_OEMESON += "-Denable_hailo=disabled"

do_install:append() {
    sed -i "s,${RECIPE_SYSROOT}${libdir},$\{libdir},g" ${D}${libdir}/pkgconfig/rpicam_app.pc
}

FILES:${PN} += "${libdir}/rpicam-apps-encoder ${libdir}/rpicam-apps-postproc ${libdir}/rpicam-apps-preview ${datadir}/rpi-camera-assets"
