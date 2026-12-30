/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  CamCapture.cpp
// \author nate
// \brief  cpp file for CamCapture component implementation class
// ======================================================================

#include "BacSbc/Components/CamCapture/CamCapture.hpp"

#include <cerrno>
#include <cstdio>
#include <cstring>

#include <Fw/Logger/Logger.hpp>
#include <Fw/Types/String.hpp>
#include <Os/File.hpp>
#include <Os/FileSystem.hpp>

#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

namespace BacSbc {

namespace {
const char* const CAPTURE_PROGRAM = "/usr/bin/rpicam-still";
const char* const THUMBNAIL_PROGRAM = "/usr/bin/bac-thumbnail";
const char* const LATEST_NAME = "latest.jpg";
const char* const LATEST_THUMB_NAME = "latest_thumb.jpg";
const char* const THUMB_SUFFIX = "_thumb.jpg";
const char* const STAGING_SUFFIX = ".part";
const char* const IMAGE_SUFFIX = ".jpg";
const long WAIT_SLICE_NS = 10L * 1000L * 1000L;
const U32 WAIT_SLICE_MS = 10;
}  // namespace

// ------------------------------------------------------------------
// Component construction and destruction
// ------------------------------------------------------------------

CamCapture ::CamCapture(const char* const compName)
    : CamCaptureComponentBase(compName),
      m_captureCount(0),
      m_captureFailCount(0),
      m_lastCaptureTime(0),
      m_lastFileSize(0),
      m_lastThumbSize(0),
      m_activeCam(Camera::Primary),
      m_seqNum(0),
      m_autoPeriodTicks(0),
      m_tickCount(0),
      m_storageFreeKiB(0),
      m_configured(false) {
    m_storageDir[0] = '\0';
    m_latestPath[0] = '\0';
    m_latestThumbPath[0] = '\0';
    this->setPrograms(CAPTURE_PROGRAM, THUMBNAIL_PROGRAM);
}

CamCapture ::~CamCapture() {}

const U32 CamCapture::CAPTURE_TIMEOUT_MS;
const U32 CamCapture::THUMBNAIL_TIMEOUT_MS;
const U32 CamCapture::STORAGE_RESERVE_KIB;

void CamCapture ::configure(const char* storageDir) {
    FW_ASSERT(storageDir != nullptr);

    const size_t dirLength = std::strlen(storageDir);
    const size_t longestName = std::strlen(LATEST_THUMB_NAME) + std::strlen(STAGING_SUFFIX);
    if ((dirLength + longestName + 2) > static_cast<size_t>(FileNameStringSize)) {
        Fw::Logger::log("CamCapture: storage path %s is too long\n", storageDir);
        return;
    }
    (void)std::strncpy(m_storageDir, storageDir, FileNameStringSize - 1);
    m_storageDir[FileNameStringSize - 1] = '\0';

    const Os::FileSystem::Status dirStatus = Os::FileSystem::createDirectory(m_storageDir);
    if ((dirStatus != Os::FileSystem::OP_OK) && !Os::FileSystem::exists(m_storageDir)) {
        Fw::Logger::log("CamCapture: cannot create storage dir %s (%d)\n", m_storageDir,
                        static_cast<I32>(dirStatus));
        return;
    }

    (void)snprintf(m_latestPath, sizeof(m_latestPath), "%s/%s", m_storageDir, LATEST_NAME);
    (void)snprintf(m_latestThumbPath, sizeof(m_latestThumbPath), "%s/%s", m_storageDir, LATEST_THUMB_NAME);

    m_configured = true;
    (void)this->storageFreeKiB(m_storageFreeKiB);
    Fw::Logger::log("CamCapture: storage %s\n", m_storageDir);
}

void CamCapture ::setPrograms(const char* captureProgram, const char* thumbnailProgram) {
    FW_ASSERT(captureProgram != nullptr);

    if (std::strlen(captureProgram) >= sizeof(m_captureProgram)) {
        Fw::Logger::log("CamCapture: capture program path is too long\n");
        return;
    }
    (void)std::strncpy(m_captureProgram, captureProgram, sizeof(m_captureProgram) - 1);
    m_captureProgram[sizeof(m_captureProgram) - 1] = '\0';

    m_thumbProgram[0] = '\0';
    if ((thumbnailProgram != nullptr) && (thumbnailProgram[0] != '\0')) {
        if (std::strlen(thumbnailProgram) >= sizeof(m_thumbProgram)) {
            Fw::Logger::log("CamCapture: thumbnail program path is too long, previews disabled\n");
        } else {
            (void)std::strncpy(m_thumbProgram, thumbnailProgram, sizeof(m_thumbProgram) - 1);
            m_thumbProgram[sizeof(m_thumbProgram) - 1] = '\0';
        }
    }
}

// ------------------------------------------------------------------
// Capture
// ------------------------------------------------------------------

bool CamCapture ::doCapture(Camera camId) {
    if (!m_configured) {
        m_captureFailCount++;
        this->log_WARNING_HI_CAPTURE_FAIL(camId, Fw::String("component not configured"));
        this->publishTelemetry();
        return false;
    }

    U32 freeKiB = 0;
    if (this->storageFreeKiB(freeKiB)) {
        m_storageFreeKiB = freeKiB;
        if (freeKiB < STORAGE_RESERVE_KIB) {
            m_captureFailCount++;
            this->log_WARNING_HI_STORAGE_LOW(freeKiB, STORAGE_RESERVE_KIB);
            this->log_WARNING_HI_CAPTURE_FAIL(camId, Fw::String("insufficient storage"));
            this->publishTelemetry();
            return false;
        }
    }

    char imagePath[FileNameStringSize];
    if (!this->buildImagePath(camId, imagePath, sizeof(imagePath))) {
        m_captureFailCount++;
        this->log_WARNING_HI_CAPTURE_FAIL(camId, Fw::String("image path too long"));
        this->publishTelemetry();
        return false;
    }

    this->log_ACTIVITY_LO_CAPTURE_START(camId);

    char camArg[12];
    (void)snprintf(camArg, sizeof(camArg), "%u", static_cast<unsigned>(camId.e));
    const char* const argv[] = {
        m_captureProgram, "--camera", camArg, "--nopreview", "--immediate", "--timeout", "1500",    "--width",
        "2028",           "--height", "1520", "--quality",   "85",          "--output",  imagePath, nullptr};

    char reason[80];
    reason[0] = '\0';
    if (!this->runProgram(argv, CAPTURE_TIMEOUT_MS, reason, sizeof(reason))) {
        m_captureFailCount++;
        this->log_WARNING_HI_CAPTURE_FAIL(camId, Fw::String(reason));
        this->publishTelemetry();
        return false;
    }

    U32 size = 0;
    if (!CamCapture::fileSize(imagePath, size) || (size == 0)) {
        (void)Os::FileSystem::removeFile(imagePath);
        m_captureFailCount++;
        this->log_WARNING_HI_CAPTURE_FAIL(camId, Fw::String("capture produced no image"));
        this->publishTelemetry();
        return false;
    }

    if (!this->publishLatest(imagePath, m_latestPath)) {
        Fw::Logger::log("CamCapture: could not refresh %s\n", m_latestPath);
    }

    m_seqNum++;
    m_captureCount++;
    m_lastFileSize = size;
    m_lastCaptureTime = static_cast<U32>(this->getTime().getSeconds());

    this->makeThumbnail(camId, imagePath);

    this->publishTelemetry();
    this->log_ACTIVITY_HI_CAPTURE_COMPLETE(camId, m_lastFileSize, Fw::String(imagePath));
    return true;
}

void CamCapture ::makeThumbnail(Camera camId, const char* imagePath) {
    m_lastThumbSize = 0;
    if (m_thumbProgram[0] == '\0') {
        return;
    }

    char thumbPath[FileNameStringSize];
    if (!CamCapture::buildThumbPath(imagePath, thumbPath, sizeof(thumbPath))) {
        this->log_WARNING_LO_THUMBNAIL_FAIL(Fw::String("preview path too long"));
        return;
    }

    const char* const argv[] = {m_thumbProgram, imagePath, thumbPath, nullptr};

    char reason[80];
    reason[0] = '\0';
    if (!this->runProgram(argv, THUMBNAIL_TIMEOUT_MS, reason, sizeof(reason))) {
        this->log_WARNING_LO_THUMBNAIL_FAIL(Fw::String(reason));
        return;
    }

    U32 size = 0;
    if (!CamCapture::fileSize(thumbPath, size) || (size == 0)) {
        (void)Os::FileSystem::removeFile(thumbPath);
        this->log_WARNING_LO_THUMBNAIL_FAIL(Fw::String("preview program produced no file"));
        return;
    }

    m_lastThumbSize = size;
    if (!this->publishLatest(thumbPath, m_latestThumbPath)) {
        Fw::Logger::log("CamCapture: could not refresh %s\n", m_latestThumbPath);
    }
    this->log_ACTIVITY_LO_THUMBNAIL_READY(size, Fw::String(thumbPath));
}

bool CamCapture ::buildImagePath(Camera camId, char* path, FwSizeType pathSize) {
    FW_ASSERT(path != nullptr);
    const U32 epoch = static_cast<U32>(this->getTime().getSeconds());
    const int written = snprintf(path, static_cast<size_t>(pathSize), "%s/cam%u_%u_%05u%s", m_storageDir,
                                 static_cast<U32>(camId.e), epoch, m_seqNum, IMAGE_SUFFIX);
    return (written > 0) && (static_cast<FwSizeType>(written) < pathSize);
}

bool CamCapture ::buildThumbPath(const char* imagePath, char* thumbPath, FwSizeType thumbPathSize) {
    FW_ASSERT(imagePath != nullptr);
    FW_ASSERT(thumbPath != nullptr);

    const size_t imageLength = std::strlen(imagePath);
    const size_t imageSuffix = std::strlen(IMAGE_SUFFIX);
    size_t stem = imageLength;
    if ((imageLength >= imageSuffix) && (std::strcmp(&imagePath[imageLength - imageSuffix], IMAGE_SUFFIX) == 0)) {
        stem = imageLength - imageSuffix;
    }
    if ((stem + std::strlen(THUMB_SUFFIX) + 1) > static_cast<size_t>(thumbPathSize)) {
        return false;
    }
    (void)std::memcpy(thumbPath, imagePath, stem);
    (void)std::strcpy(&thumbPath[stem], THUMB_SUFFIX);
    return true;
}

bool CamCapture ::runProgram(const char* const argv[], U32 timeoutMs, char* reason, FwSizeType reasonSize) {
    FW_ASSERT(argv != nullptr);
    FW_ASSERT(argv[0] != nullptr);

    // The children start at SCHED_OTHER, whatever the priority of this thread.
    sched_param param = {};
    const int policy = sched_getscheduler(0);
    if ((policy >= 0) && (sched_getparam(0, &param) == 0)) {
        (void)sched_setscheduler(0, policy | SCHED_RESET_ON_FORK, &param);
    }

    const pid_t pid = fork();
    if (pid < 0) {
        (void)snprintf(reason, static_cast<size_t>(reasonSize), "fork failed, errno %d", errno);
        return false;
    }

    if (pid == 0) {
        // Child: async-signal-safe calls only.
        const int devNull = ::open("/dev/null", O_WRONLY);
        if (devNull >= 0) {
            (void)dup2(devNull, STDOUT_FILENO);
            (void)dup2(devNull, STDERR_FILENO);
            if (devNull > STDERR_FILENO) {
                (void)::close(devNull);
            }
        }
        (void)execvp(argv[0], const_cast<char* const*>(argv));
        _exit(127);
    }

    // The only reaper of the child: nothing in the process handles SIGCHLD.
    int status = 0;
    U32 waited = 0;
    while (waited < timeoutMs) {
        const pid_t done = waitpid(pid, &status, WNOHANG);
        if (done == pid) {
            if (WIFEXITED(status)) {
                const int code = WEXITSTATUS(status);
                if (code == 0) {
                    return true;
                }
                (void)snprintf(reason, static_cast<size_t>(reasonSize), "program exited %d", code);
                return false;
            }
            if (WIFSIGNALED(status)) {
                (void)snprintf(reason, static_cast<size_t>(reasonSize), "program killed by signal %d",
                               WTERMSIG(status));
                return false;
            }
            (void)snprintf(reason, static_cast<size_t>(reasonSize), "program ended abnormally");
            return false;
        }
        if (done < 0) {
            (void)snprintf(reason, static_cast<size_t>(reasonSize), "waitpid failed, errno %d", errno);
            return false;
        }
        struct timespec slice = {0, WAIT_SLICE_NS};
        (void)nanosleep(&slice, nullptr);
        waited += WAIT_SLICE_MS;
    }

    (void)kill(pid, SIGKILL);
    (void)waitpid(pid, &status, 0);
    (void)snprintf(reason, static_cast<size_t>(reasonSize), "timed out after %u ms", timeoutMs);
    return false;
}

bool CamCapture ::publishLatest(const char* source, const char* stablePath) {
    FW_ASSERT(source != nullptr);
    FW_ASSERT(stablePath != nullptr);

    char staging[FileNameStringSize];
    const int written = snprintf(staging, sizeof(staging), "%s%s", stablePath, STAGING_SUFFIX);
    if ((written <= 0) || (static_cast<size_t>(written) >= sizeof(staging))) {
        return false;
    }
    if (Os::FileSystem::copyFile(source, staging) != Os::FileSystem::OP_OK) {
        return false;
    }
    if (Os::FileSystem::rename(staging, stablePath) != Os::FileSystem::OP_OK) {
        (void)Os::FileSystem::removeFile(staging);
        return false;
    }
    return true;
}

bool CamCapture ::fileSize(const char* path, U32& size) {
    FW_ASSERT(path != nullptr);
    Os::File file;
    if (file.open(path, Os::File::OPEN_READ) != Os::File::OP_OK) {
        return false;
    }
    FwSizeType measured = 0;
    const bool ok = (file.size(measured) == Os::File::OP_OK);
    file.close();
    if (ok) {
        size = static_cast<U32>(measured);
    }
    return ok;
}

bool CamCapture ::storageFreeKiB(U32& freeKiB) const {
    if (m_storageDir[0] == '\0') {
        return false;
    }
    FwSizeType total = 0;
    FwSizeType free = 0;
    if (Os::FileSystem::getFreeSpace(m_storageDir, total, free) != Os::FileSystem::OP_OK) {
        return false;
    }
    freeKiB = static_cast<U32>(free / 1024);
    return true;
}

void CamCapture ::publishTelemetry() {
    this->tlmWrite_captureCount(m_captureCount);
    this->tlmWrite_captureFailCount(m_captureFailCount);
    this->tlmWrite_lastCaptureTime(m_lastCaptureTime);
    this->tlmWrite_lastFileSize(m_lastFileSize);
    this->tlmWrite_lastThumbSize(m_lastThumbSize);
    this->tlmWrite_autoCapturePeriod(m_autoPeriodTicks);
    this->tlmWrite_storageFreeKiB(m_storageFreeKiB);
}

// ----------------------------------------------------------------------
// Handler implementations for typed input ports
// ----------------------------------------------------------------------

void CamCapture ::schedIn_handler(FwIndexType portNum, U32 context) {
    U32 freeKiB = 0;
    if (this->storageFreeKiB(freeKiB)) {
        m_storageFreeKiB = freeKiB;
    }

    if (m_autoPeriodTicks == 0) {
        this->publishTelemetry();
        return;
    }

    m_tickCount++;
    if (m_tickCount < m_autoPeriodTicks) {
        this->publishTelemetry();
        return;
    }
    m_tickCount = 0;
    (void)this->doCapture(m_activeCam);
}

void CamCapture ::pingIn_handler(FwIndexType portNum, U32 key) {
    this->pingOut_out(0, key);
}

// ----------------------------------------------------------------------
// Handler implementations for commands
// ----------------------------------------------------------------------

void CamCapture ::CAPTURE_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, Camera camId) {
    const bool ok = this->doCapture(camId);
    this->cmdResponse_out(opCode, cmdSeq, ok ? Fw::CmdResponse::OK : Fw::CmdResponse::EXECUTION_ERROR);
}

void CamCapture ::SET_CAMERA_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, Camera camId) {
    m_activeCam = camId;
    this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::OK);
}

void CamCapture ::SET_AUTO_CAPTURE_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, U32 periodTicks) {
    m_autoPeriodTicks = periodTicks;
    m_tickCount = 0;
    this->log_ACTIVITY_HI_AUTO_CAPTURE_SET(periodTicks);
    this->publishTelemetry();
    this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::OK);
}

void CamCapture ::RESET_COUNTERS_cmdHandler(FwOpcodeType opCode, U32 cmdSeq) {
    // m_seqNum is not reset: it is part of the image file names.
    m_captureCount = 0;
    m_captureFailCount = 0;
    m_lastCaptureTime = 0;
    m_lastFileSize = 0;
    m_lastThumbSize = 0;
    this->publishTelemetry();
    this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::OK);
}

}  // namespace BacSbc
