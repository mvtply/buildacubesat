/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BacSbc_SystemdNotifyTester_HPP
#define BacSbc_SystemdNotifyTester_HPP

#include <sys/socket.h>
#include <sys/un.h>

#include <string>

#include "BacSbc/Components/SystemdNotify/SystemdNotify.hpp"
#include "SystemdNotifyGTestBase.hpp"

namespace BacSbc {

class SystemdNotifyTester : public SystemdNotifyGTestBase {
  public:
    static const U32 MAX_HISTORY_SIZE = 10;
    static const FwEnumStoreType TEST_INSTANCE_ID = 0;

    SystemdNotifyTester();
    ~SystemdNotifyTester();

    void test_no_socket();
    void test_path_socket();
    void test_abstract_socket();
    void test_missing_socket();
    void test_long_path();
    void test_throttle_cleared();

  private:
    void connectPorts();
    void initComponents();

    //! A datagram socket bound to the address, or -1.
    static int bindReceiver(const sockaddr_un& addr, socklen_t size);
    //! The datagram the socket received within a second, empty if none came.
    static std::string receive(int fd);

    SystemdNotify component;
};

}  // namespace BacSbc

#endif
