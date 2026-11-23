# SPDX-License-Identifier: Apache-2.0

module BacSbc {

  # ----------------------------------------------------------------------
  # Base ID Convention
  # ----------------------------------------------------------------------
  #
  # All Base IDs follow the 8-digit hex format: 0xDSSCCxxx
  #
  # Where:
  #   D   = Deployment digit (1 for this deployment)
  #   SS  = Subtopology digits (00 for main topology, 01-05 for subtopologies)
  #   CC  = Component digits (00, 01, 02, etc.)
  #   xxx = Reserved for internal component items (events, commands, telemetry)
  #

  # ----------------------------------------------------------------------
  # Defaults
  # ----------------------------------------------------------------------

  module Default {
    constant QUEUE_SIZE = 10
    # Above glibc's 128 KiB minimum on aarch64: F Prime clamps a stack at or below it, warning.
    constant STACK_SIZE = 256 * 1024
  }

  # ----------------------------------------------------------------------
  # Active component instances
  # ----------------------------------------------------------------------

  instance rateGroup1: Svc.ActiveRateGroup base id 0x10001000 \
    queue size Default.QUEUE_SIZE \
    stack size Default.STACK_SIZE \
    priority 43

  instance rateGroup2: Svc.ActiveRateGroup base id 0x10002000 \
    queue size Default.QUEUE_SIZE \
    stack size Default.STACK_SIZE \
    priority 42

  instance rateGroup3: Svc.ActiveRateGroup base id 0x10003000 \
    queue size Default.QUEUE_SIZE \
    stack size Default.STACK_SIZE \
    priority 41

  instance cmdSeq: Svc.CmdSequencer base id 0x10004000 \
    queue size Default.QUEUE_SIZE \
    stack size Default.STACK_SIZE \
    priority 40

  instance cspBridge: BacSbc.CspBridge base id 0x10005000 \
    queue size Default.QUEUE_SIZE \
    stack size Default.STACK_SIZE \
    priority 40

  instance hkCollector: BacSbc.HkCollector base id 0x10006000 \
    queue size Default.QUEUE_SIZE \
    stack size Default.STACK_SIZE \
    priority 50

  # 30 s of capture at 0.25 Hz: 8 schedIn, 8 pingIn and the commands behind them.
  instance camCapture: BacSbc.CamCapture base id 0x10007000 \
    queue size 30 \
    stack size Default.STACK_SIZE \
    priority 90

  # ----------------------------------------------------------------------
  # Queued component instances
  # ----------------------------------------------------------------------


  # ----------------------------------------------------------------------
  # Passive component instances
  # ----------------------------------------------------------------------

  instance chronoTime: Svc.ChronoTime base id 0x10010000

  instance rateGroupDriver: Svc.RateGroupDriver base id 0x10011000

  instance systemResources: Svc.SystemResources base id 0x10012000

  instance timer: Svc.LinuxTimer base id 0x10013000

  instance comDriver: Drv.TcpClient base id 0x10014000

  instance cspInterface: Roci.CspInterface base id 0x10016000

  instance systemdNotify: BacSbc.SystemdNotify base id 0x10017000

  instance imuSpi: Drv.LinuxSpiDriver base id 0x10015000 \
  {
    phase Fpp.ToCpp.Phases.configComponents """
    // Without /dev/spidev1.0 every transfer returns SPI_OPEN_ERR, which HkCollector reports.
    (void) imuSpi.open(1, 0, Drv::SPI_FREQUENCY_1MHZ, Drv::SPI_MODE_CPOL_HIGH_CPHA_HIGH);
    """
  }

  instance imuInt: Drv.LinuxGpioDriver base id 0x10018000 \
  {
    phase Fpp.ToCpp.Phases.configComponents """
    // RP1 is gpiochip0 on the 6.6 kernel of the image.
    (void) imuInt.open("/dev/gpiochip0", 12, Drv::LinuxGpioDriver::GPIO_INPUT);
    """
  }

  instance imuReset: Drv.LinuxGpioDriver base id 0x10019000 \
  {
    phase Fpp.ToCpp.Phases.configComponents """
    (void) imuReset.open("/dev/gpiochip0", 16, Drv::LinuxGpioDriver::GPIO_OUTPUT, Fw::Logic::LOW);
    """
  }

  instance imuWake: Drv.LinuxGpioDriver base id 0x1001A000 \
  {
    phase Fpp.ToCpp.Phases.configComponents """
    (void) imuWake.open("/dev/gpiochip0", 24, Drv::LinuxGpioDriver::GPIO_OUTPUT, Fw::Logic::HIGH);
    """
  }

}
