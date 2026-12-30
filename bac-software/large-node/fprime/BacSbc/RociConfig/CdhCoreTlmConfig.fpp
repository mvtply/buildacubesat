module CdhCore{

    instance tlmSend: Svc.TlmPacketizer base id CdhCoreConfig.BASE_ID + 0x06000 \
        queue size CdhCoreConfig.QueueSizes.tlmSend \
        stack size CdhCoreConfig.StackSizes.tlmSend \
        priority CdhCoreConfig.Priorities.tlmSend \
    {
        phase Fpp.ToCpp.Phases.configComponents """
        CdhCore::tlmSend.setPacketList(
            BacSbc::BacSbc_BacSbcPacketsTlmPackets::packetList,
            BacSbc::BacSbc_BacSbcPacketsTlmPackets::omittedChannels,
            2,
            Svc::TlmPacketizer_GroupConfig(Fw::Enabled::ENABLED, Fw::Enabled::DISABLED, Svc::RateLogic::ON_CHANGE_MIN_OR_EVERY_MAX, 0, 10)
        );
        """
    }
}
