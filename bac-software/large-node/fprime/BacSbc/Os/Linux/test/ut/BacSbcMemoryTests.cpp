/* SPDX-License-Identifier: Apache-2.0 */

#include <gtest/gtest.h>
#include <sys/sysinfo.h>

#include <Os/Memory.hpp>

TEST(BacSbcMemory, UsedIsTotalLessFree) {
    Os::Memory::Usage usage;
    ASSERT_EQ(Os::Memory::getUsage(usage), Os::Memory::Status::OP_OK);
    struct sysinfo info;
    ASSERT_EQ(sysinfo(&info), 0);
    const FwSizeType total = static_cast<FwSizeType>(info.totalram) * info.mem_unit;
    const FwSizeType free = static_cast<FwSizeType>(info.freeram) * info.mem_unit;
    const FwSizeType expected = total - free;
    ASSERT_EQ(usage.total, total);
    // How far apart the right answer (total less free) and the old one (free) are.
    const FwSizeType gap = (expected > free) ? (expected - free) : (free - expected);
    if (gap < total / 50) {
        GTEST_SKIP() << "free memory is within 2 % of half the total: both answers agree";
    }
    const FwSizeType drift = (usage.used > expected) ? (usage.used - expected) : (expected - usage.used);
    ASSERT_LT(drift, gap / 2);
}

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
