/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  CamCaptureTester.cpp
// \brief  cpp file for CamCapture unit tests
// ======================================================================

#include "CamCaptureTester.hpp"

#include <sched.h>
#include <sys/stat.h>

#include <cstdio>
#include <cstring>

#include <Os/FileSystem.hpp>

namespace BacSbc {

const char* const CamCaptureTester::STORAGE_DIR = "./camcapture_ut_images";
const char* const CamCaptureTester::FIXTURE_PATH = "./camcapture_ut_fixture.jpg";
const char* const CamCaptureTester::THUMB_FIXTURE_PATH = "./camcapture_ut_thumb_fixture.jpg";
const char* const CamCaptureTester::CAPTURE_SCRIPT = "./camcapture_ut_capture.sh";
const char* const CamCaptureTester::THUMB_SCRIPT = "./camcapture_ut_thumb.sh";

CamCaptureTester ::CamCaptureTester()
    : CamCaptureGTestBase("Tester", CamCaptureTester::MAX_HISTORY_SIZE), component("CamCapture") {
    this->initComponents();
    this->connectPorts();
    this->setTestTime(Fw::Time(TEST_EPOCH, 0U));
    this->cleanStorage();
}

CamCaptureTester ::~CamCaptureTester() {
    this->cleanStorage();
}

const U32 CamCaptureTester::TEST_EPOCH;
const U32 CamCaptureTester::FIXTURE_SIZE;
const U32 CamCaptureTester::THUMB_FIXTURE_SIZE;
const U32 CamCaptureTester::MAX_HISTORY_SIZE;

// ----------------------------------------------------------------------
// Helpers
// ----------------------------------------------------------------------

namespace {
void writeScript(const char* path, const char* body) {
    std::FILE* const file = std::fopen(path, "w");
    ASSERT_NE(file, nullptr) << "cannot write " << path;
    (void)std::fprintf(file, "#!/bin/sh\n%s\n", body);
    (void)std::fclose(file);
    ASSERT_EQ(chmod(path, 0755), 0) << "cannot make " << path << " executable";
}

void writeFile(const char* path, U32 size, int fill) {
    std::FILE* const file = std::fopen(path, "wb");
    ASSERT_NE(file, nullptr) << "cannot write " << path;
    for (U32 i = 0; i < size; i++) {
        (void)std::fputc(fill, file);
    }
    (void)std::fclose(file);
}
}  // namespace

void CamCaptureTester ::writeFixtures() {
    writeFile(FIXTURE_PATH, FIXTURE_SIZE, 0xAB);
    writeFile(THUMB_FIXTURE_PATH, THUMB_FIXTURE_SIZE, 0xCD);
    char body[256];
    (void)std::snprintf(body, sizeof(body), "for last; do :; done\ncp %s \"$last\"", FIXTURE_PATH);
    writeScript(CAPTURE_SCRIPT, body);
    (void)std::snprintf(body, sizeof(body), "cp %s \"$2\"", THUMB_FIXTURE_PATH);
    writeScript(THUMB_SCRIPT, body);
}

void CamCaptureTester ::configureWithFixture() {
    this->writeFixtures();
    this->component.setPrograms(CAPTURE_SCRIPT, THUMB_SCRIPT);
    this->component.configure(STORAGE_DIR);
}

void CamCaptureTester ::configureWithProgram(const char* program) {
    this->component.setPrograms(program, "");
    this->component.configure(STORAGE_DIR);
}

void CamCaptureTester ::configureWithThumbnailProgram(const char* thumbnailProgram) {
    this->writeFixtures();
    this->component.setPrograms(CAPTURE_SCRIPT, thumbnailProgram);
    this->component.configure(STORAGE_DIR);
}

void CamCaptureTester ::tickSchedIn() {
    this->invoke_to_schedIn(0, 0);
    this->dispatchOne();
}

void CamCaptureTester ::expectedImagePath(char* path, FwSizeType pathSize, U8 camera, U32 seq) const {
    (void)std::snprintf(path, static_cast<size_t>(pathSize), "%s/cam%u_%u_%05u.jpg", STORAGE_DIR,
                        static_cast<U32>(camera), TEST_EPOCH, seq);
}

void CamCaptureTester ::expectedThumbPath(char* path, FwSizeType pathSize, U8 camera, U32 seq) const {
    (void)std::snprintf(path, static_cast<size_t>(pathSize), "%s/cam%u_%u_%05u_thumb.jpg", STORAGE_DIR,
                        static_cast<U32>(camera), TEST_EPOCH, seq);
}

void CamCaptureTester ::cleanStorage() {
    char path[FileNameStringSize];
    for (U8 camera = 0; camera < 2; camera++) {
        for (U32 seq = 0; seq < 8; seq++) {
            this->expectedImagePath(path, sizeof(path), camera, seq);
            (void)Os::FileSystem::removeFile(path);
            this->expectedThumbPath(path, sizeof(path), camera, seq);
            (void)Os::FileSystem::removeFile(path);
        }
    }
    for (const char* name : {"latest.jpg", "latest.jpg.part", "latest_thumb.jpg",
                             "latest_thumb.jpg.part"}) {
        (void)std::snprintf(path, sizeof(path), "%s/%s", STORAGE_DIR, name);
        (void)Os::FileSystem::removeFile(path);
    }
    (void)Os::FileSystem::removeFile(FIXTURE_PATH);
    (void)Os::FileSystem::removeFile(THUMB_FIXTURE_PATH);
    (void)Os::FileSystem::removeFile(CAPTURE_SCRIPT);
    (void)Os::FileSystem::removeFile(THUMB_SCRIPT);
    (void)Os::FileSystem::removeDirectory(STORAGE_DIR);
}

// ----------------------------------------------------------------------
// Tests
// ----------------------------------------------------------------------

void CamCaptureTester ::test_capture_success() {
    this->configureWithFixture();

    this->sendCmd_CAPTURE(0, 10, Camera(Camera::Primary));
    this->dispatchOne();

    char expected[FileNameStringSize];
    this->expectedImagePath(expected, sizeof(expected), 0, 0);

    ASSERT_EVENTS_CAPTURE_START_SIZE(1);
    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(1);
    ASSERT_EVENTS_CAPTURE_COMPLETE(0, Camera(Camera::Primary), FIXTURE_SIZE, expected);
    ASSERT_EVENTS_CAPTURE_FAIL_SIZE(0);

    ASSERT_TLM_captureCount_SIZE(1);
    ASSERT_TLM_captureCount(0, 1);
    ASSERT_TLM_lastFileSize(0, FIXTURE_SIZE);
    ASSERT_TLM_lastCaptureTime(0, TEST_EPOCH);
    ASSERT_TLM_captureFailCount(0, 0);

    ASSERT_CMD_RESPONSE_SIZE(1);
    ASSERT_CMD_RESPONSE(0, CamCapture::OPCODE_CAPTURE, 10, Fw::CmdResponse::OK);
    EXPECT_NE(sched_getscheduler(0) & SCHED_RESET_ON_FORK, 0) << "the capture program kept this thread's priority";

    EXPECT_TRUE(Os::FileSystem::exists(expected)) << "the image was not kept";
    char latest[FileNameStringSize];
    (void)std::snprintf(latest, sizeof(latest), "%s/latest.jpg", STORAGE_DIR);
    EXPECT_TRUE(Os::FileSystem::exists(latest)) << "the stable latest path was not refreshed";

    U32 latestSize = 0;
    EXPECT_TRUE(CamCapture::fileSize(latest, latestSize));
    EXPECT_EQ(latestSize, FIXTURE_SIZE);

    char staging[FileNameStringSize];
    (void)std::snprintf(staging, sizeof(staging), "%s.part", latest);
    EXPECT_FALSE(Os::FileSystem::exists(staging)) << "staging file left behind";
}

void CamCaptureTester ::test_capture_program_failure() {
    this->configureWithProgram("false");

    this->sendCmd_CAPTURE(0, 11, Camera(Camera::Primary));
    this->dispatchOne();

    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(0);
    ASSERT_EVENTS_CAPTURE_FAIL_SIZE(1);
    ASSERT_EVENTS_CAPTURE_FAIL(0, Camera(Camera::Primary), "program exited 1");
    ASSERT_TLM_captureFailCount(0, 1);
    ASSERT_TLM_captureCount(0, 0);
    ASSERT_CMD_RESPONSE(0, CamCapture::OPCODE_CAPTURE, 11, Fw::CmdResponse::EXECUTION_ERROR);
}

void CamCaptureTester ::test_capture_without_image() {
    this->configureWithProgram("true");

    this->sendCmd_CAPTURE(0, 12, Camera(Camera::Primary));
    this->dispatchOne();

    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(0);
    ASSERT_EVENTS_CAPTURE_FAIL_SIZE(1);
    ASSERT_EVENTS_CAPTURE_FAIL(0, Camera(Camera::Primary), "capture produced no image");
    ASSERT_TLM_captureFailCount(0, 1);
    ASSERT_CMD_RESPONSE(0, CamCapture::OPCODE_CAPTURE, 12, Fw::CmdResponse::EXECUTION_ERROR);
}

void CamCaptureTester ::test_not_configured() {
    this->sendCmd_CAPTURE(0, 13, Camera(Camera::Secondary));
    this->dispatchOne();

    ASSERT_EVENTS_CAPTURE_START_SIZE(0);
    ASSERT_EVENTS_CAPTURE_FAIL_SIZE(1);
    ASSERT_EVENTS_CAPTURE_FAIL(0, Camera(Camera::Secondary), "component not configured");
    ASSERT_CMD_RESPONSE(0, CamCapture::OPCODE_CAPTURE, 13, Fw::CmdResponse::EXECUTION_ERROR);
}

void CamCaptureTester ::test_auto_capture_period() {
    this->configureWithFixture();

    this->tickSchedIn();
    this->tickSchedIn();
    ASSERT_EVENTS_CAPTURE_START_SIZE(0);
    ASSERT_TLM_autoCapturePeriod(0, 0);

    this->sendCmd_SET_AUTO_CAPTURE(0, 14, 3);
    this->dispatchOne();
    ASSERT_EVENTS_AUTO_CAPTURE_SET_SIZE(1);
    ASSERT_EVENTS_AUTO_CAPTURE_SET(0, 3);
    ASSERT_CMD_RESPONSE(0, CamCapture::OPCODE_SET_AUTO_CAPTURE, 14, Fw::CmdResponse::OK);
    this->clearHistory();

    this->tickSchedIn();
    this->tickSchedIn();
    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(0);

    this->tickSchedIn();
    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(1);

    this->clearHistory();
    this->tickSchedIn();
    this->tickSchedIn();
    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(0);
    this->tickSchedIn();
    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(1);
}

void CamCaptureTester ::test_set_camera() {
    this->configureWithFixture();

    this->sendCmd_SET_CAMERA(0, 15, Camera(Camera::Secondary));
    this->dispatchOne();
    ASSERT_CMD_RESPONSE(0, CamCapture::OPCODE_SET_CAMERA, 15, Fw::CmdResponse::OK);

    this->sendCmd_SET_AUTO_CAPTURE(0, 16, 1);
    this->dispatchOne();
    this->clearHistory();

    this->tickSchedIn();

    char expected[FileNameStringSize];
    this->expectedImagePath(expected, sizeof(expected), 1, 0);
    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(1);
    ASSERT_EVENTS_CAPTURE_COMPLETE(0, Camera(Camera::Secondary), FIXTURE_SIZE, expected);
    EXPECT_TRUE(Os::FileSystem::exists(expected));
}

void CamCaptureTester ::test_thumbnail_success() {
    this->configureWithFixture();

    this->sendCmd_CAPTURE(0, 17, Camera(Camera::Primary));
    this->dispatchOne();

    char thumb[FileNameStringSize];
    this->expectedThumbPath(thumb, sizeof(thumb), 0, 0);

    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(1);
    ASSERT_EVENTS_THUMBNAIL_READY_SIZE(1);
    ASSERT_EVENTS_THUMBNAIL_READY(0, THUMB_FIXTURE_SIZE, thumb);
    ASSERT_EVENTS_THUMBNAIL_FAIL_SIZE(0);
    ASSERT_TLM_lastThumbSize(0, THUMB_FIXTURE_SIZE);

    EXPECT_TRUE(Os::FileSystem::exists(thumb));
    char latestThumb[FileNameStringSize];
    (void)std::snprintf(latestThumb, sizeof(latestThumb), "%s/latest_thumb.jpg", STORAGE_DIR);
    EXPECT_TRUE(Os::FileSystem::exists(latestThumb)) << "the stable preview path was not refreshed";
    U32 size = 0;
    EXPECT_TRUE(CamCapture::fileSize(latestThumb, size));
    EXPECT_EQ(size, THUMB_FIXTURE_SIZE);
}

void CamCaptureTester ::test_thumbnail_failure() {
    this->configureWithThumbnailProgram("false");

    this->sendCmd_CAPTURE(0, 18, Camera(Camera::Primary));
    this->dispatchOne();

    char expected[FileNameStringSize];
    this->expectedImagePath(expected, sizeof(expected), 0, 0);

    ASSERT_EVENTS_CAPTURE_COMPLETE_SIZE(1);
    ASSERT_EVENTS_CAPTURE_FAIL_SIZE(0);
    ASSERT_EVENTS_THUMBNAIL_READY_SIZE(0);
    ASSERT_EVENTS_THUMBNAIL_FAIL_SIZE(1);
    ASSERT_TLM_lastThumbSize(0, 0);
    ASSERT_TLM_captureCount(0, 1);
    ASSERT_CMD_RESPONSE(0, CamCapture::OPCODE_CAPTURE, 18, Fw::CmdResponse::OK);
    EXPECT_TRUE(Os::FileSystem::exists(expected));
}

void CamCaptureTester ::test_thumb_path() {
    char thumb[64];

    EXPECT_TRUE(CamCapture::buildThumbPath("/data/images/cam0_1_00002.jpg", thumb, sizeof(thumb)));
    EXPECT_STREQ(thumb, "/data/images/cam0_1_00002_thumb.jpg");

    EXPECT_TRUE(CamCapture::buildThumbPath("/data/images/frame", thumb, sizeof(thumb)));
    EXPECT_STREQ(thumb, "/data/images/frame_thumb.jpg");

    char small[8];
    EXPECT_FALSE(CamCapture::buildThumbPath("/data/images/cam0.jpg", small, sizeof(small)));
}

}  // namespace BacSbc
