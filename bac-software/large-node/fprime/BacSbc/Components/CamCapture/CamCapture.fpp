# SPDX-License-Identifier: Apache-2.0

module BacSbc {
    enum Camera : U8 {
      Primary = 0,
      Secondary = 1
    }

    @ Captures still images from the CSI cameras by running the platform capture program.
    active component CamCapture {

        # ------------------------------------------------------------------
        # Commands
        # ------------------------------------------------------------------

        @ Trigger a single image capture.
        async command CAPTURE( \
            camId: Camera @< Camera to capture from
        )

        @ Select the camera for automatic captures.
        async command SET_CAMERA( \
            camId: Camera @< Camera for automatic captures
        )

        @ Set the automatic capture period in scheduler ticks, 0 disables it.
        async command SET_AUTO_CAPTURE( \
            periodTicks: U32 @< Ticks between automatic captures, 0 to disable
        )

        @ Reset the capture and failure counters.
        async command RESET_COUNTERS

        # ------------------------------------------------------------------
        # Telemetry
        # ------------------------------------------------------------------

        @ Total images captured since last reset.
        telemetry captureCount: U32

        @ Total capture attempts that failed since last reset.
        telemetry captureFailCount: U32

        @ Time of the last successful capture, in seconds.
        telemetry lastCaptureTime: U32

        @ File size of the last captured image in bytes.
        telemetry lastFileSize: U32

        @ File size of the last preview in bytes, 0 when none was produced.
        telemetry lastThumbSize: U32

        @ Automatic capture period in scheduler ticks, 0 when disabled.
        telemetry autoCapturePeriod: U32

        @ Free space on the image storage filesystem, in kibibytes.
        telemetry storageFreeKiB: U32

        # ------------------------------------------------------------------
        # Events
        # ------------------------------------------------------------------

        @ Image capture started.
        event CAPTURE_START( \
            camId: Camera @< Camera being captured
        ) \
            severity activity low \
            format "CamCapture: capture started on camera {}"

        @ Image capture completed successfully.
        event CAPTURE_COMPLETE( \
            camId: Camera           @< Camera that was captured
            fileSize: U32       @< Image file size in bytes
            filename: string size FileNameStringSize @< Path to the captured image
        ) \
            severity activity high \
            format "CamCapture: captured cam {} of {} bytes into {}"

        @ Image capture failed.
        event CAPTURE_FAIL( \
            camId: Camera              @< Camera that failed
            reason: string size 80 @< Failure reason
        ) \
            severity warning high \
            format "CamCapture: capture failed on camera {}, {}"

        @ Preview of the last capture ready to downlink.
        event THUMBNAIL_READY( \
            fileSize: U32                            @< Preview size in bytes
            filename: string size FileNameStringSize @< Path to the preview
        ) \
            severity activity low \
            format "CamCapture: preview of {} bytes ready at {}"

        @ Preview could not be derived; the capture itself succeeded.
        event THUMBNAIL_FAIL( \
            reason: string size 80 @< Failure reason
        ) \
            severity warning low \
            format "CamCapture: preview failed, {}"

        @ Automatic capture period changed.
        event AUTO_CAPTURE_SET( \
            periodTicks: U32 @< New period in scheduler ticks, 0 when disabled
        ) \
            severity activity high \
            format "CamCapture: automatic capture period set to {} ticks"

        @ Free space below the reserve; the capture is refused.
        event STORAGE_LOW( \
            freeKiB: U32     @< Free space on the storage filesystem
            requiredKiB: U32 @< Reserve kept free on the storage filesystem
        ) \
            severity warning high \
            format "CamCapture: storage low, {} KiB free of the {} KiB reserve"

        # ------------------------------------------------------------------
        # Ports
        # ------------------------------------------------------------------

        @ Scheduler input
        async input port schedIn: Svc.Sched

        @ Health ping input
        async input port pingIn: Svc.Ping

        @ Health ping output
        output port pingOut: Svc.Ping

        ###############################################################################
        # Standard AC Ports: Required for Channels, Events, Commands, and Parameters  #
        ###############################################################################
        @ Port for requesting the current time
        time get port timeCaller

        @ Enables command handling
        import Fw.Command

        @ Enables event handling
        import Fw.Event

        @ Enables telemetry channels handling
        import Fw.Channel
    }
}
