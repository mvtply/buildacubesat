// SPDX-License-Identifier: Apache-2.0
// Test-only diagnostics/fault injection. Packet data uses the SPI model, not MMIO.
using System;
using System.Collections.Generic;
using Antmicro.Renode.Core;
using Antmicro.Renode.Peripherals.Bus;

namespace Antmicro.Renode.Peripherals.RadioLab
{
    public class Lr2021TestControl : IDoubleWordPeripheral, IKnownSize
    {
        public Lr2021TestControl(IMachine machine, int endpointId)
        {
            this.endpointId = endpointId;
        }

        public uint ReadDoubleWord(long offset)
        {
            Func<uint, uint> read;
            return readers.TryGetValue(endpointId, out read) ? read((uint)offset) : 0;
        }

        public void WriteDoubleWord(long offset, uint value)
        {
            Action<uint, uint> write;
            if(writers.TryGetValue(endpointId, out write)) write((uint)offset, value);
        }

        public void Reset() { }
        public long Size { get { return 0x1000; } }
        public void SetTraceFile(string path) { tracePath = path; }

        public static void RegisterControl(int id, Func<uint, uint> read, Action<uint, uint> write)
        {
            readers[id] = read;
            writers[id] = write;
        }

        public static void Trace(int endpoint, string kind, byte[] payload, string detail)
        {
            if(tracePath == null) return;
            lock(sync)
            {
                System.IO.File.AppendAllText(tracePath, string.Format(
                    "SIM_PACKET seq={0} node={1} event={2} {3} bytes={4} hex={5}\n",
                    ++traceSequence, endpoint, kind, detail, payload.Length,
                    BitConverter.ToString(payload).Replace("-", " ")));
            }
        }

        private readonly int endpointId;
        private static readonly object sync = new object();
        private static string tracePath;
        private static uint traceSequence;
        private static readonly Dictionary<int, Func<uint, uint>> readers = new Dictionary<int, Func<uint, uint>>();
        private static readonly Dictionary<int, Action<uint, uint>> writers = new Dictionary<int, Action<uint, uint>>();
    }
}
