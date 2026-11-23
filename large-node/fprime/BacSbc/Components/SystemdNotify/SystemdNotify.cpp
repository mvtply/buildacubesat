/* SPDX-License-Identifier: Apache-2.0 */
#include "BacSbc/Components/SystemdNotify/SystemdNotify.hpp"

#include <fcntl.h>
#include <unistd.h>

#include <cerrno>
#include <cstddef>
#include <cstdlib>
#include <cstring>

#include "Fw/Types/Assert.hpp"

namespace BacSbc {

namespace {
constexpr char WATCHDOG_MESSAGE[] = "WATCHDOG=1";
}

SystemdNotify::SystemdNotify(const char* compName) : SystemdNotifyComponentBase(compName) {}

SystemdNotify::~SystemdNotify() {
    if (this->m_socket >= 0) {
        (void)close(this->m_socket);
    }
}

void SystemdNotify::configure() {
    FW_ASSERT(this->m_socket < 0, static_cast<FwAssertArgType>(this->m_socket));
    const char* const path = std::getenv("NOTIFY_SOCKET");
    if ((path == nullptr) || (path[0] == '\0')) {
        return;
    }
    const size_t length = std::strlen(path);
    if (length >= sizeof(this->m_address.sun_path)) {
        this->log_WARNING_LO_NOTIFY_FAILED(ENAMETOOLONG);
        return;
    }
    this->m_address.sun_family = AF_UNIX;
    std::memcpy(this->m_address.sun_path, path, length);
    // A leading @ names an abstract socket, whose address starts with a NUL.
    if (this->m_address.sun_path[0] == '@') {
        this->m_address.sun_path[0] = '\0';
    }
    this->m_addressSize = static_cast<socklen_t>(offsetof(sockaddr_un, sun_path) + length);
    this->m_socket = socket(AF_UNIX, SOCK_DGRAM, 0);
    if (this->m_socket < 0) {
        this->log_WARNING_LO_NOTIFY_FAILED(errno);
        return;
    }
    // A child the process forks needs no copy of the socket.
    (void)fcntl(this->m_socket, F_SETFD, FD_CLOEXEC);
}

void SystemdNotify::WdogStroke_handler(FwIndexType portNum, U32 code) {
    (void)portNum;
    (void)code;
    if (this->m_socket < 0) {
        return;
    }
    const ssize_t sent = sendto(this->m_socket, WATCHDOG_MESSAGE, sizeof(WATCHDOG_MESSAGE) - 1U, 0,
                                reinterpret_cast<const sockaddr*>(&this->m_address), this->m_addressSize);
    if (sent < 0) {
        this->log_WARNING_LO_NOTIFY_FAILED(errno);
    } else {
        this->log_WARNING_LO_NOTIFY_FAILED_ThrottleClear();
    }
}

}  // namespace BacSbc
