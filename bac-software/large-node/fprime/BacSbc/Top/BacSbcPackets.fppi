# SPDX-License-Identifier: Apache-2.0

telemetry packets BacSbcPackets {

  packet Cdh id 1 group 1 {
    CdhCore.cmdDisp.CommandsDispatched
    CdhCore.cmdDisp.CommandErrors
    CdhCore.cmdDisp.CommandsDropped
    CdhCore.$health.PingLateWarnings
    cmdSeq.CS_LoadCommands
    cmdSeq.CS_CancelCommands
    cmdSeq.CS_CommandsExecuted
    cmdSeq.CS_SequencesCompleted
    cmdSeq.CS_Errors
  }

  packet Files id 2 group 1 {
    FileHandling.fileUplink.FilesReceived
    FileHandling.fileUplink.PacketsReceived
    FileHandling.fileUplink.Warnings
    FileHandling.fileDownlink.FilesSent
    FileHandling.fileDownlink.PacketsSent
    FileHandling.fileDownlink.Warnings
    FileHandling.fileManager.CommandsExecuted
    FileHandling.fileManager.Errors
  }

  packet RateGroups id 3 group 1 {
    rateGroup1.RgMaxTime
    rateGroup1.RgCycleSlips
    rateGroup2.RgMaxTime
    rateGroup2.RgCycleSlips
    rateGroup3.RgMaxTime
    rateGroup3.RgCycleSlips
  }

  packet Resources id 4 group 1 {
    systemResources.CPU
    systemResources.CPU_00
    systemResources.CPU_01
    systemResources.CPU_02
    systemResources.CPU_03
    systemResources.MEMORY_TOTAL
    systemResources.MEMORY_USED
    systemResources.NON_VOLATILE_TOTAL
    systemResources.NON_VOLATILE_FREE
  }

  # SystemResources writes a core's channel only on a board with that core; the CM5 has four.
  packet MoreCores id 5 group 2 {
    systemResources.CPU_04
    systemResources.CPU_05
    systemResources.CPU_06
    systemResources.CPU_07
    systemResources.CPU_08
    systemResources.CPU_09
    systemResources.CPU_10
    systemResources.CPU_11
    systemResources.CPU_12
    systemResources.CPU_13
    systemResources.CPU_14
    systemResources.CPU_15
  }

  packet Com id 6 group 1 {
    ComCcsds.comQueue.comQueueDepth
    ComCcsds.comQueue.buffQueueDepth
    ComCcsds.commsBufferManager.TotalBuffs
    ComCcsds.commsBufferManager.CurrBuffs
    ComCcsds.commsBufferManager.HiBuffs
    ComCcsds.commsBufferManager.NoBuffs
    ComCcsds.commsBufferManager.EmptyBuffs
  }

  packet DataProducts id 7 group 1 {
    DataProducts.dpBufferManager.TotalBuffs
    DataProducts.dpBufferManager.CurrBuffs
    DataProducts.dpBufferManager.HiBuffs
    DataProducts.dpBufferManager.NoBuffs
    DataProducts.dpBufferManager.EmptyBuffs
    DataProducts.dpCat.CatalogDps
    DataProducts.dpCat.DpsSent
    DataProducts.dpMgr.NumBytes
    DataProducts.dpMgr.NumDataProducts
    DataProducts.dpMgr.NumFailedAllocations
    DataProducts.dpMgr.NumSuccessfulAllocations
    DataProducts.dpWriter.NumBuffersReceived
    DataProducts.dpWriter.NumBytesWritten
    DataProducts.dpWriter.NumErrors
    DataProducts.dpWriter.NumFailedWrites
    DataProducts.dpWriter.NumSuccessfulWrites
  }

  packet Bridge id 8 group 1 {
    cspBridge.aliveNodes
    cspBridge.lastRxNode
    cspBridge.rxCount
    cspBridge.txCount
    cspBridge.errCount
    cspBridge.pwrAlertCount
    cspBridge.fdirAlertCount
  }

  # A packet goes out whole with its newest member's time: no heartbeat count shares one with housekeeping.
  packet EpsNode id 9 group 1 {
    cspBridge.epsHk
  }

  packet Mcu1Node id 10 group 1 {
    cspBridge.mcu1Hk
  }

  packet Mcu2Node id 11 group 1 {
    cspBridge.mcu2Hk
  }

  packet EpsHeartbeat id 21 group 1 {
    cspBridge.epsHbCount
  }

  packet Mcu1Heartbeat id 22 group 1 {
    cspBridge.mcu1HbCount
  }

  packet Mcu2Heartbeat id 23 group 1 {
    cspBridge.mcu2HbCount
  }

  # One packet per HK sensor: a packet goes out whole, a silent sensor's channels as zeros.
  packet Imu id 13 group 1 {
    hkCollector.imuQuatW
    hkCollector.imuQuatX
    hkCollector.imuQuatY
    hkCollector.imuQuatZ
  }

  # Ids 12 and 19 stay unused: other layouts had them.
  packet CpuTemp id 24 group 1 {
    hkCollector.cpuTemp
  }

  packet Camera id 14 group 1 {
    camCapture.autoCapturePeriod
    camCapture.captureCount
    camCapture.captureFailCount
    camCapture.lastCaptureTime
    camCapture.lastFileSize
    camCapture.lastThumbSize
    camCapture.storageFreeKiB
  }

  packet Versions id 15 group 2 {
    CdhCore.version.FrameworkVersion
    CdhCore.version.ProjectVersion
  }

  packet Packetizer id 16 group 2 {
    CdhCore.tlmSend.GroupConfigs
    CdhCore.tlmSend.SectionEnabled
  }

  packet CanLink id 17 group 1 {
    cspInterface.canTx
    cspInterface.canTxError
    cspInterface.canDrop
    cspInterface.canRx
    cspInterface.canRxError
    cspInterface.canFrame
    cspInterface.canRoute
  }

  packet CanLink2 id 20 group 1 {
    cspInterface.can2Tx
    cspInterface.can2TxError
    cspInterface.can2Drop
    cspInterface.can2Rx
    cspInterface.can2RxError
    cspInterface.can2Frame
  }

  packet Sensors id 18 group 1 {
    hkCollector.sensorStatus
    imuSpi.SPI_Bytes
  }

# The BacSbc deployment declares no library and no custom version.
} omit {
  CdhCore.version.LibraryVersion01
  CdhCore.version.LibraryVersion02
  CdhCore.version.LibraryVersion03
  CdhCore.version.LibraryVersion04
  CdhCore.version.LibraryVersion05
  CdhCore.version.LibraryVersion06
  CdhCore.version.LibraryVersion07
  CdhCore.version.LibraryVersion08
  CdhCore.version.LibraryVersion09
  CdhCore.version.LibraryVersion10
  CdhCore.version.CustomVersion01
  CdhCore.version.CustomVersion02
  CdhCore.version.CustomVersion03
  CdhCore.version.CustomVersion04
  CdhCore.version.CustomVersion05
  CdhCore.version.CustomVersion06
  CdhCore.version.CustomVersion07
  CdhCore.version.CustomVersion08
  CdhCore.version.CustomVersion09
  CdhCore.version.CustomVersion10
  # HkCollector never writes imuTemp (#86), so no packet carries it.
  hkCollector.imuTemp
}
