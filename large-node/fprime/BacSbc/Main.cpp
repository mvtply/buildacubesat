/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  Main.cpp
// \brief main program for the F' application. Intended for CLI-based systems (Linux, macOS)
//
// ======================================================================
// Used to access topology functions
#include <BacSbc/Top/BacSbcTopology.hpp>
// OSAL initialization
#include <Os/Os.hpp>
// Used for signal handling shutdown
#include <signal.h>
// Used for command line argument processing
#include <getopt.h>
// Used for printf functions
#include <cstdlib>

/**
 * \brief print command line help message
 *
 * This will print a command line help message including the available command line arguments.
 *
 * @param app: name of application
 */
void print_usage(const char* app) {
    (void)printf("Usage: ./%s [options]\n-a\thostname/IP address\n-p\tport_number\n-c\tCAN interface (default: bac-can1)\n"
                 "-r\tCAN 2 interface for the failover (default: none)\n"
                 "-i\timage storage directory (default: /data/images)\n"
                 "-l\tevent log directory (default: /data/log)\n",
                 app);
}

/**
 * \brief shutdown topology cycling on signal
 *
 * The reference topology allows for a simulated cycling of the rate groups. This simulated cycling needs to be stopped
 * in order for the program to shutdown. This is done via handling signals such that it is performed via Ctrl-C
 *
 * @param signum
 */
static void signalHandler(int signum) {
    BacSbc::stopRateGroups();
}

/**
 * \brief execute the program
 *
 * This F´ program is designed to run in standard environments (e.g. Linux/macOs running on a laptop). Thus it uses
 * command line inputs to specify how to connect.
 *
 * @param argc: argument count supplied to program
 * @param argv: argument values supplied to program
 * @return: 0 on success, something else on failure
 */
int main(int argc, char* argv[]) {
    I32 option = 0;
    CHAR* hostname = nullptr;
    U16 port_number = 0;
    // The SocketCAN interface name is assigned by the kernel and by udev, not
    // by the hardware, so it is deployment configuration rather than a build
    // constant. Left unset it keeps the TopologyState default.
    const CHAR* can_interface = nullptr;
    const CHAR* redundant_can_interface = nullptr;
    const CHAR* image_dir = nullptr;
    const CHAR* log_dir = nullptr;

    Os::init();

    // Loop while reading the getopt supplied options
    while ((option = getopt(argc, argv, "hp:a:c:r:i:l:")) != -1) {
        switch (option) {
            // Handle the -a argument for address/hostname
            case 'a':
                hostname = optarg;
                break;
            // Handle the -p port number argument
            case 'p':
                port_number = static_cast<U16>(atoi(optarg));
                break;
            // Handle the -c CAN interface argument
            case 'c':
                can_interface = optarg;
                break;
            // Handle the -r CAN 2 interface argument
            case 'r':
                redundant_can_interface = optarg;
                break;
            // Handle the -i image storage directory argument
            case 'i':
                image_dir = optarg;
                break;
            // Handle the -l event log directory argument
            case 'l':
                log_dir = optarg;
                break;
            // Cascade intended: help output
            case 'h':
            // Cascade intended: help output
            case '?':
            // Default case: output help and exit
            default:
                print_usage(argv[0]);
                return (option == 'h') ? 0 : 1;
        }
    }
    // Object for communicating state to the topology
    BacSbc::TopologyState inputs;
    inputs.hostname = hostname;
    inputs.port = port_number;
    if (can_interface != nullptr) {
        inputs.canInterface = can_interface;
    }
    inputs.redundantCanInterface = redundant_can_interface;
    if (image_dir != nullptr) {
        inputs.imageStorageDir = image_dir;
    }
    if (log_dir != nullptr) {
        inputs.eventLogDir = log_dir;
    }

    // Setup program shutdown via Ctrl-C
    signal(SIGINT, signalHandler);
    signal(SIGTERM, signalHandler);
    (void)printf("Hit Ctrl-C to quit\n");

    // Setup, cycle, and teardown topology
    BacSbc::setupTopology(inputs);
    BacSbc::startRateGroups(Fw::TimeInterval(1, 0));  // Program loop cycling rate groups at 1Hz
    BacSbc::teardownTopology(inputs);
    (void)printf("Exiting...\n");
    return 0;
}
