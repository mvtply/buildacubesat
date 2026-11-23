/* SPDX-License-Identifier: Apache-2.0 */
#include "SystemdNotifyTester.hpp"

TEST(Notify, NoSocket) {
    BacSbc::SystemdNotifyTester tester;
    tester.test_no_socket();
}

TEST(Notify, PathSocket) {
    BacSbc::SystemdNotifyTester tester;
    tester.test_path_socket();
}

TEST(Notify, AbstractSocket) {
    BacSbc::SystemdNotifyTester tester;
    tester.test_abstract_socket();
}

TEST(Notify, MissingSocket) {
    BacSbc::SystemdNotifyTester tester;
    tester.test_missing_socket();
}

TEST(Notify, LongPath) {
    BacSbc::SystemdNotifyTester tester;
    tester.test_long_path();
}

TEST(Notify, ThrottleCleared) {
    BacSbc::SystemdNotifyTester tester;
    tester.test_throttle_cleared();
}

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
