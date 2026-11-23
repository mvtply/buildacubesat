/* SPDX-License-Identifier: Apache-2.0 */
#include "SystemdNotifyTester.hpp"

#include <poll.h>
#include <unistd.h>

#include <cerrno>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace BacSbc {

namespace {
constexpr char WATCHDOG_MESSAGE[] = "WATCHDOG=1";
constexpr U32 STROKE_CODE = 0x5A5AU;
}  // namespace

SystemdNotifyTester::SystemdNotifyTester()
    : SystemdNotifyGTestBase("Tester", SystemdNotifyTester::MAX_HISTORY_SIZE), component("SystemdNotify") {
    this->initComponents();
    this->connectPorts();
}

SystemdNotifyTester::~SystemdNotifyTester() {
    (void)unsetenv("NOTIFY_SOCKET");
}

int SystemdNotifyTester::bindReceiver(const sockaddr_un& addr, socklen_t size) {
    const int fd = socket(AF_UNIX, SOCK_DGRAM, 0);
    if ((fd >= 0) && (bind(fd, reinterpret_cast<const sockaddr*>(&addr), size) != 0)) {
        (void)close(fd);
        return -1;
    }
    return fd;
}

std::string SystemdNotifyTester::receive(int fd) {
    pollfd ready{fd, POLLIN, 0};
    if (poll(&ready, 1, 1000) != 1) {
        return std::string();
    }
    char buffer[64] = {0};
    const ssize_t got = recv(fd, buffer, sizeof(buffer), 0);
    return (got > 0) ? std::string(buffer, static_cast<size_t>(got)) : std::string();
}

void SystemdNotifyTester::test_no_socket() {
    ASSERT_EQ(unsetenv("NOTIFY_SOCKET"), 0);
    this->component.configure();
    this->invoke_to_WdogStroke(0, STROKE_CODE);
    ASSERT_EQ(setenv("NOTIFY_SOCKET", "", 1), 0);
    this->component.configure();
    this->invoke_to_WdogStroke(0, STROKE_CODE);
    ASSERT_EVENTS_SIZE(0);
}

void SystemdNotifyTester::test_path_socket() {
    char dir[] = "/tmp/bac-notify-XXXXXX";
    ASSERT_NE(mkdtemp(dir), nullptr);
    const std::string path = std::string(dir) + "/notify";
    sockaddr_un addr{};
    addr.sun_family = AF_UNIX;
    std::memcpy(addr.sun_path, path.c_str(), path.size());
    const int fd = bindReceiver(addr, static_cast<socklen_t>(sizeof(addr)));
    ASSERT_GE(fd, 0);
    ASSERT_EQ(setenv("NOTIFY_SOCKET", path.c_str(), 1), 0);
    this->component.configure();

    this->invoke_to_WdogStroke(0, STROKE_CODE);
    EXPECT_EQ(receive(fd), WATCHDOG_MESSAGE);
    this->invoke_to_WdogStroke(0, STROKE_CODE);
    EXPECT_EQ(receive(fd), WATCHDOG_MESSAGE);
    ASSERT_EVENTS_SIZE(0);

    (void)close(fd);
    (void)unlink(path.c_str());
    (void)rmdir(dir);
}

void SystemdNotifyTester::test_abstract_socket() {
#if defined(__linux__)
    char name[48] = {0};
    const int length = std::snprintf(name, sizeof(name), "@bac-notify-test-%d", static_cast<int>(getpid()));
    ASSERT_GT(length, 0);
    sockaddr_un addr{};
    addr.sun_family = AF_UNIX;
    std::memcpy(addr.sun_path, name, static_cast<size_t>(length));
    addr.sun_path[0] = '\0';
    const int fd = bindReceiver(addr, static_cast<socklen_t>(offsetof(sockaddr_un, sun_path) + length));
    ASSERT_GE(fd, 0);
    ASSERT_EQ(setenv("NOTIFY_SOCKET", name, 1), 0);
    this->component.configure();

    this->invoke_to_WdogStroke(0, STROKE_CODE);
    EXPECT_EQ(receive(fd), WATCHDOG_MESSAGE);
    ASSERT_EVENTS_SIZE(0);
    (void)close(fd);
#else
    GTEST_SKIP() << "abstract sockets are Linux only";
#endif
}

void SystemdNotifyTester::test_missing_socket() {
    char path[48] = {0};
    (void)std::snprintf(path, sizeof(path), "/tmp/bac-notify-missing-%d", static_cast<int>(getpid()));
    (void)unlink(path);
    ASSERT_EQ(setenv("NOTIFY_SOCKET", path, 1), 0);
    this->component.configure();
    ASSERT_EVENTS_SIZE(0);

    this->invoke_to_WdogStroke(0, STROKE_CODE);
    ASSERT_EVENTS_NOTIFY_FAILED_SIZE(1);
    ASSERT_EVENTS_NOTIFY_FAILED(0, ENOENT);
    this->invoke_to_WdogStroke(0, STROKE_CODE);
    ASSERT_EVENTS_NOTIFY_FAILED_SIZE(1);
}

void SystemdNotifyTester::test_long_path() {
    const std::string path = "/tmp/" + std::string(200, 'x');
    ASSERT_EQ(setenv("NOTIFY_SOCKET", path.c_str(), 1), 0);
    this->component.configure();
    ASSERT_EVENTS_NOTIFY_FAILED_SIZE(1);
    ASSERT_EVENTS_NOTIFY_FAILED(0, ENAMETOOLONG);

    this->invoke_to_WdogStroke(0, STROKE_CODE);
    ASSERT_EVENTS_SIZE(1);
}

void SystemdNotifyTester::test_throttle_cleared() {
    char dir[] = "/tmp/bac-notify-XXXXXX";
    ASSERT_NE(mkdtemp(dir), nullptr);
    const std::string path = std::string(dir) + "/notify";
    ASSERT_EQ(setenv("NOTIFY_SOCKET", path.c_str(), 1), 0);
    this->component.configure();

    this->invoke_to_WdogStroke(0, STROKE_CODE);
    this->invoke_to_WdogStroke(0, STROKE_CODE);
    ASSERT_EVENTS_NOTIFY_FAILED_SIZE(1);
    sockaddr_un addr{};
    addr.sun_family = AF_UNIX;
    std::memcpy(addr.sun_path, path.c_str(), path.size());
    const int fd = bindReceiver(addr, static_cast<socklen_t>(sizeof(addr)));
    ASSERT_GE(fd, 0);
    this->invoke_to_WdogStroke(0, STROKE_CODE);
    EXPECT_EQ(receive(fd), WATCHDOG_MESSAGE);
    (void)close(fd);
    (void)unlink(path.c_str());

    this->invoke_to_WdogStroke(0, STROKE_CODE);
    ASSERT_EVENTS_NOTIFY_FAILED_SIZE(2);
    ASSERT_EVENTS_NOTIFY_FAILED(1, ENOENT);
    (void)rmdir(dir);
}

}  // namespace BacSbc
