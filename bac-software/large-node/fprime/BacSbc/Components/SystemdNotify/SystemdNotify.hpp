/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BacSbc_SystemdNotify_HPP
#define BacSbc_SystemdNotify_HPP

#include <sys/socket.h>
#include <sys/un.h>

#include "BacSbc/Components/SystemdNotify/SystemdNotifyComponentAc.hpp"

namespace BacSbc {

class SystemdNotify final : public SystemdNotifyComponentBase {
  public:
    explicit SystemdNotify(const char* compName);
    ~SystemdNotify() override;

    //! Opens the socket NOTIFY_SOCKET names; unset or empty, as outside systemd, the strokes send nothing.
    void configure();

  private:
    void WdogStroke_handler(FwIndexType portNum, U32 code) override;

    sockaddr_un m_address{};
    socklen_t m_addressSize = 0;
    int m_socket = -1;
};

}  // namespace BacSbc

#endif
