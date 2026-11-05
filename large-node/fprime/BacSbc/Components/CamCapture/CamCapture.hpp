/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  CamCapture.hpp
// \author nate
// \brief  hpp file for CamCapture component implementation class
// ======================================================================

#ifndef BacSbc_CamCapture_HPP
#define BacSbc_CamCapture_HPP

#include "BacSbc/Components/CamCapture/CamCaptureComponentAc.hpp"

namespace BacSbc {

class CamCapture final : public CamCaptureComponentBase {
  public:
    // ----------------------------------------------------------------------
    // Component construction and destruction
    // ----------------------------------------------------------------------

    //! Construct CamCapture object
    CamCapture(const char* const compName  //!< The component name
    );

    //! Destroy CamCapture object
    ~CamCapture();

    static const U32 CAPTURE_TIMEOUT_MS = 20000;
    static const U32 THUMBNAIL_TIMEOUT_MS = 10000;
    //! Free space kept on the image filesystem; a capture below it is refused.
    static const U32 STORAGE_RESERVE_KIB = 32768;

    //! Create the storage directory.
    void configure(const char* storageDir);

    //! Test seam: an empty thumbnailProgram disables previews. The topology does not call this.
    void setPrograms(const char* captureProgram, const char* thumbnailProgram);

    // ------------------------------------------------------------------
    // Helpers
    // ------------------------------------------------------------------

    //! Replace the .jpg extension with _thumb.jpg, or append it.
    //! @return false when the result does not fit
    static bool buildThumbPath(const char* imagePath, char* thumbPath, FwSizeType thumbPathSize);

    static bool fileSize(const char* path, U32& size);

  private:
    // ----------------------------------------------------------------------
    // Handler implementations for typed input ports
    // ----------------------------------------------------------------------

    //! Handler implementation for schedIn
    //!
    //! Scheduler input
    void schedIn_handler(FwIndexType portNum,  //!< The port number
                         U32 context           //!< The call order
                         ) override;

    //! Handler implementation for pingIn
    //!
    //! Health ping input
    void pingIn_handler(FwIndexType portNum,  //!< The port number
                        U32 key               //!< The key value
                        ) override;

  private:
    // ----------------------------------------------------------------------
    // Handler implementations for commands
    // ----------------------------------------------------------------------

    //! Handler implementation for command CAPTURE
    //!
    //! Trigger a single image capture.
    void CAPTURE_cmdHandler(FwOpcodeType opCode,  //!< The opcode
                            U32 cmdSeq,           //!< The command sequence number
                            Camera camId          //!< Camera to capture from
                            ) override;

    //! Handler implementation for command SET_CAMERA
    //!
    //! Select the camera for automatic captures.
    void SET_CAMERA_cmdHandler(FwOpcodeType opCode,  //!< The opcode
                               U32 cmdSeq,           //!< The command sequence number
                               Camera camId          //!< Camera for automatic captures
                               ) override;

    //! Handler implementation for command SET_AUTO_CAPTURE
    void SET_AUTO_CAPTURE_cmdHandler(FwOpcodeType opCode,  //!< The opcode
                                     U32 cmdSeq,           //!< The command sequence number
                                     U32 periodTicks       //!< Ticks between captures, 0 to disable
                                     ) override;

    //! Handler implementation for command RESET_COUNTERS
    void RESET_COUNTERS_cmdHandler(FwOpcodeType opCode,  //!< The opcode
                                   U32 cmdSeq            //!< The command sequence number
                                   ) override;

    // ------------------------------------------------------------------
    // Internal helpers
    // ------------------------------------------------------------------

    //! Capture one image, then derive its preview.
    //! @return true when an image file was produced
    bool doCapture(Camera camId);

    //! A failed preview does not fail the capture.
    void makeThumbnail(Camera camId, const char* imagePath);

    //! Path of the next image, cam<id>_<epoch>_<seq>.jpg in the storage directory.
    bool buildImagePath(Camera camId, char* path, FwSizeType pathSize);

    //! Run a nullptr-terminated argv and kill it after timeoutMs.
    //! @return true when the program exited with status 0
    bool runProgram(const char* const argv[], U32 timeoutMs, char* reason, FwSizeType reasonSize);

    //! Copy source to stablePath through a staging name and a rename.
    bool publishLatest(const char* source, const char* stablePath);

    bool storageFreeKiB(U32& freeKiB) const;

    void publishTelemetry();

    // ------------------------------------------------------------------
    // State
    // ------------------------------------------------------------------

    U32 m_captureCount;      //!< Total images captured
    U32 m_captureFailCount;  //!< Total failed capture attempts
    U32 m_lastCaptureTime;   //!< Epoch seconds of last capture
    U32 m_lastFileSize;      //!< Size of last captured image (bytes)
    U32 m_lastThumbSize;     //!< Size of last preview (bytes), 0 when none
    Camera m_activeCam;      //!< Camera used for scheduled captures
    U32 m_seqNum;            //!< Monotonic image sequence number
    U32 m_autoPeriodTicks;   //!< Automatic capture period, 0 when disabled
    U32 m_tickCount;         //!< Scheduler ticks since the last automatic capture
    U32 m_storageFreeKiB;    //!< Last free space reading

    char m_storageDir[FileNameStringSize];       //!< Image storage path
    char m_latestPath[FileNameStringSize];       //!< Stable path to the newest image
    char m_latestThumbPath[FileNameStringSize];  //!< Stable path to the newest preview
    char m_captureProgram[FileNameStringSize];   //!< Capture program
    char m_thumbProgram[FileNameStringSize];     //!< Preview program, empty disables previews
    bool m_configured;                           //!< Storage directory is usable
};

}  // namespace BacSbc

#endif
