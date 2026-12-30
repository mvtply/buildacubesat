/* SPDX-License-Identifier: Apache-2.0 */

// ----------------------------------------------------------------------
// CamCaptureTestMain.cpp
// ----------------------------------------------------------------------

#include "CamCaptureTester.hpp"

TEST(Capture, Success) {
    BacSbc::CamCaptureTester tester;
    tester.test_capture_success();
}

TEST(Capture, ProgramFailure) {
    BacSbc::CamCaptureTester tester;
    tester.test_capture_program_failure();
}

TEST(Capture, WithoutImage) {
    BacSbc::CamCaptureTester tester;
    tester.test_capture_without_image();
}

TEST(Capture, NotConfigured) {
    BacSbc::CamCaptureTester tester;
    tester.test_not_configured();
}

TEST(Schedule, AutoCapturePeriod) {
    BacSbc::CamCaptureTester tester;
    tester.test_auto_capture_period();
}

TEST(Schedule, SetCamera) {
    BacSbc::CamCaptureTester tester;
    tester.test_set_camera();
}

TEST(Thumbnail, Success) {
    BacSbc::CamCaptureTester tester;
    tester.test_thumbnail_success();
}

TEST(Thumbnail, FailureKeepsTheImage) {
    BacSbc::CamCaptureTester tester;
    tester.test_thumbnail_failure();
}

TEST(Thumbnail, PathDerivation) {
    BacSbc::CamCaptureTester tester;
    tester.test_thumb_path();
}

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
