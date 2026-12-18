/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  BacSbcPacketsTest.cpp
// \brief  The packet set of BacSbcPackets.fppi through the TlmPacketizer of the pinned F Prime
// ======================================================================

#include <gtest/gtest.h>

#include <memory>
#include <set>
#include <vector>

#include "BacSbc/Components/CspBridge/CspBridgeComponentAc.hpp"
#include "BacSbc/Components/CspBridge/NodeHkSerializableAc.hpp"
#include "BacSbc/Components/HkCollector/HkCollectorComponentAc.hpp"
#include "BacSbc/Top/BacSbcTopologyAc.hpp"
#include "BacSbc/Top/BacSbc_BacSbcPacketsTlmPacketsAc.hpp"
#include "Svc/TlmPacketizer/TlmPacketizer.hpp"

namespace Svc {

// TlmPacketizer names this class its friend: the test calls the handlers its ports would.
class TlmPacketizerTester {
  public:
    static void recv(TlmPacketizer& packetizer, FwChanIdType id, Fw::Time time, Fw::TlmBuffer& value) {
        packetizer.TlmRecv_handler(0, id, time, value);
    }

    static void run(TlmPacketizer& packetizer) { packetizer.Run_handler(0, 0); }
};

}  // namespace Svc

namespace {

constexpr U32 NODES = 3;
// The group configuration of CdhCoreTlmConfig.fpp: on change, and again every 10 cycles.
constexpr U32 EVERY_MAX = 10;

// The ids of CspBridge's channels, which its generated base keeps protected.
struct Ids : BacSbc::CspBridgeComponentBase {
    static FwChanIdType hk(U32 node) {
        const FwChanIdType local[NODES] = {CHANNELID_EPSHK, CHANNELID_MCU1HK, CHANNELID_MCU2HK};
        return static_cast<FwChanIdType>(BacSbc::BaseIds::BacSbc_cspBridge) + local[node];
    }

    static FwChanIdType hb(U32 node) {
        const FwChanIdType local[NODES] = {CHANNELID_EPSHBCOUNT, CHANNELID_MCU1HBCOUNT, CHANNELID_MCU2HBCOUNT};
        return static_cast<FwChanIdType>(BacSbc::BaseIds::BacSbc_cspBridge) + local[node];
    }
};

// The ids of HkCollector's channels, protected the same way.
struct HkIds : BacSbc::HkCollectorComponentBase {
    static FwChanIdType quatW() { return base() + CHANNELID_IMUQUATW; }

    static FwChanIdType temp() { return base() + CHANNELID_IMUTEMP; }

    static FwChanIdType cpuTemp() { return base() + CHANNELID_CPUTEMP; }

  private:
    static FwChanIdType base() { return static_cast<FwChanIdType>(BacSbc::BaseIds::BacSbc_hkCollector); }
};

struct Sent {
    FwTlmPacketizeIdType id;
    U32 seconds;
};

std::vector<Sent> g_sent;

void onPacket(Fw::PassiveComponentBase* comp, FwIndexType portNum, Fw::ComBuffer& data, U32 context) {
    FwPacketDescriptorType descriptor = 0;
    FwTlmPacketizeIdType id = 0;
    Fw::Time time;
    data.resetDeser();
    ASSERT_EQ(data.deserializeTo(descriptor), Fw::FW_SERIALIZE_OK);
    ASSERT_EQ(data.deserializeTo(id), Fw::FW_SERIALIZE_OK);
    ASSERT_EQ(data.deserializeTo(time), Fw::FW_SERIALIZE_OK);
    g_sent.push_back({id, time.getSeconds()});
}

//! The packets of the set that carry channel id.
std::set<FwTlmPacketizeIdType> packetsOf(FwChanIdType id) {
    std::set<FwTlmPacketizeIdType> found;
    const Svc::TlmPacketizerPacketList& set = BacSbc::BacSbc_BacSbcPacketsTlmPackets::packetList;
    for (FwChanIdType p = 0; p < set.numEntries; p++) {
        for (FwChanIdType c = 0; c < set.list[p]->numEntries; c++) {
            if (set.list[p]->list[c].id == id) {
                found.insert(set.list[p]->id);
            }
        }
    }
    return found;
}

//! Whether the set omits channel id.
bool omitted(FwChanIdType id) {
    const Svc::TlmPacketizerPacket& omit = BacSbc::BacSbc_BacSbcPacketsTlmPackets::omittedChannels;
    for (FwChanIdType c = 0; c < omit.numEntries; c++) {
        if (omit.list[c].id == id) {
            return true;
        }
    }
    return false;
}

//! A TlmPacketizer with the BacSbc packet set and the group configuration of the deployment.
class Downlink {
  public:
    Downlink() {
        g_sent.clear();
        m_packetizer.init(10, 0);
        m_packetizer.setPacketList(BacSbc::BacSbc_BacSbcPacketsTlmPackets::packetList,
                                   BacSbc::BacSbc_BacSbcPacketsTlmPackets::omittedChannels, 2,
                                   Svc::TlmPacketizer_GroupConfig(Fw::Enabled::ENABLED, Fw::Enabled::DISABLED,
                                                                  Svc::RateLogic::ON_CHANGE_MIN_OR_EVERY_MAX, 0,
                                                                  EVERY_MAX));
        // The topology connects PktSend[0] alone, the primary section.
        m_capture.init();
        m_capture.addCallComp(&m_packetizer, onPacket);
        m_packetizer.set_PktSend_OutputPort(0, &m_capture);
    }

    // The queue that init made goes with deinit, not with the destructor.
    ~Downlink() { m_packetizer.deinit(); }

    void writeHk(U32 node, U32 seconds) {
        BacSbc::NodeHk hk;
        Fw::TlmBuffer value;
        ASSERT_EQ(value.serializeFrom(hk), Fw::FW_SERIALIZE_OK);
        Svc::TlmPacketizerTester::recv(m_packetizer, Ids::hk(node), Fw::Time(seconds, 0), value);
    }

    void writeHeartbeat(U32 node, U32 seconds, U32 count) {
        Fw::TlmBuffer value;
        ASSERT_EQ(value.serializeFrom(count), Fw::FW_SERIALIZE_OK);
        Svc::TlmPacketizerTester::recv(m_packetizer, Ids::hb(node), Fw::Time(seconds, 0), value);
    }

    //! Run one cycle and return what it sent.
    std::vector<Sent> cycle() {
        g_sent.clear();
        Svc::TlmPacketizerTester::run(m_packetizer);
        return g_sent;
    }

  private:
    Svc::TlmPacketizer m_packetizer{"tlmSend"};
    Fw::InputComPort m_capture;
};

TEST(Packets, HousekeepingApartFromHeartbeats) {
    for (U32 node = 0; node < NODES; node++) {
        ASSERT_FALSE(packetsOf(Ids::hk(node)).empty()) << "node " << node;
        ASSERT_FALSE(packetsOf(Ids::hb(node)).empty()) << "node " << node;
        for (U32 other = 0; other < NODES; other++) {
            for (FwTlmPacketizeIdType id : packetsOf(Ids::hb(other))) {
                ASSERT_EQ(packetsOf(Ids::hk(node)).count(id), 0U) << "packet " << id;
            }
        }
    }
}

TEST(Packets, HeartbeatBeforeHousekeeping) {
    for (U32 node = 0; node < NODES; node++) {
        std::unique_ptr<Downlink> link(new Downlink());
        link->writeHeartbeat(node, 10, 1);
        const std::vector<Sent> sent = link->cycle();
        ASSERT_FALSE(sent.empty()) << "node " << node;
        for (const Sent& s : sent) {
            ASSERT_EQ(packetsOf(Ids::hb(node)).count(s.id), 1U) << "node " << node << " packet " << s.id;
            ASSERT_EQ(packetsOf(Ids::hk(node)).count(s.id), 0U) << "zeroed housekeeping, node " << node;
            ASSERT_EQ(s.seconds, 10U);
        }
    }
}

TEST(Packets, HousekeepingStopsWhileHeartbeatsGoOn) {
    for (U32 node = 0; node < NODES; node++) {
        std::unique_ptr<Downlink> link(new Downlink());
        link->writeHk(node, 20);
        const std::vector<Sent> first = link->cycle();
        ASSERT_FALSE(first.empty()) << "node " << node;
        for (const Sent& s : first) {
            ASSERT_EQ(packetsOf(Ids::hk(node)).count(s.id), 1U) << "node " << node;
            ASSERT_EQ(s.seconds, 20U);
        }

        // The heartbeats go on: none of them sends the housekeeping again under its time
        for (U32 second = 30; second < 30 + 2 * EVERY_MAX; second++) {
            link->writeHeartbeat(node, second, second);
            for (const Sent& s : link->cycle()) {
                if (packetsOf(Ids::hk(node)).count(s.id) == 1U) {
                    ASSERT_EQ(s.seconds, 20U) << "old housekeeping under a newer time, node " << node;
                } else {
                    ASSERT_EQ(packetsOf(Ids::hb(node)).count(s.id), 1U) << "node " << node << " packet " << s.id;
                    ASSERT_EQ(s.seconds, second);
                }
            }
        }
    }
}

TEST(Packets, HousekeepingAgainEveryMaxWithItsOwnTime) {
    std::unique_ptr<Downlink> link(new Downlink());
    link->writeHk(0, 20);
    (void)link->cycle();
    U32 resent = 0;
    for (U32 i = 0; i < EVERY_MAX; i++) {
        for (const Sent& s : link->cycle()) {
            ASSERT_EQ(packetsOf(Ids::hk(0)).count(s.id), 1U);
            ASSERT_EQ(s.seconds, 20U);
            resent++;
        }
    }
    ASSERT_EQ(resent, 1U);
}

TEST(Packets, ImuTempInNoPacket) {
    ASSERT_FALSE(packetsOf(HkIds::quatW()).empty());
    ASSERT_TRUE(packetsOf(HkIds::temp()).empty());
    ASSERT_TRUE(omitted(HkIds::temp()));
}

TEST(Packets, CpuTempAlone) {
    // A failed read writes nothing, so no other channel can send its zero.
    const std::set<FwTlmPacketizeIdType> packets = packetsOf(HkIds::cpuTemp());
    ASSERT_EQ(packets.size(), 1U);
    const Svc::TlmPacketizerPacketList& set = BacSbc::BacSbc_BacSbcPacketsTlmPackets::packetList;
    for (FwChanIdType p = 0; p < set.numEntries; p++) {
        if (set.list[p]->id == *packets.begin()) {
            ASSERT_EQ(set.list[p]->numEntries, 1U);
        }
    }
}

}  // namespace

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
