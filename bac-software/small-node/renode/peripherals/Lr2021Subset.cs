// SPDX-License-Identifier: Apache-2.0
// Test-only, intentionally incomplete LR2021 command subset. Not an RF model.
// Protocol reference: Semtech lr20xx_driver at USP commit 540bba008477a8969e554b8d10dbf90ff6160c8e.
using System;
using System.Collections.Generic;
using Antmicro.Renode.Core;
using Antmicro.Renode.Peripherals.SPI;
using Antmicro.Renode.Peripherals.Timers;
using Antmicro.Renode.Time;

namespace Antmicro.Renode.Peripherals.RadioLab
{
    public class Lr2021Subset : ISPIPeripheral, IGPIOReceiver
    {
        public Lr2021Subset(IMachine machine, int endpointId)
        {
            this.endpointId = endpointId;
            Busy = new GPIO();
            IRQ = new GPIO();
            busyTimer = new LimitTimer(machine.ClockSource, 1000000, this, "busy", 200,
                direction: Direction.Ascending, workMode: WorkMode.OneShot, eventEnabled: true);
            busyTimer.LimitReached += delegate { if(!forceBusy) Busy.Unset(); };
            operation = new LimitTimer(machine.ClockSource, 1000000, this, "operation", 5000,
                direction: Direction.Ascending, workMode: WorkMode.OneShot, eventEnabled: true);
            operation.LimitReached += Complete;
            Reset();
            endpoints[endpointId] = this;
            Lr2021TestControl.RegisterControl(endpointId, Diagnostic, Fault);
        }

        public void Reset()
        {
            busyTimer.Reset();
            operation.Reset();
            Busy.Unset();
            IRQ.Unset();
            selected = readResponse = inReset = forceBusy = dropNext = false;
            rejected = commandFailed = false;
            txExpires = false;
            ready = frequency = irq = irqMask = Unknown = Commands = Delivered = Dropped = Aborted = 0;
            packetType = -1;
            modulation = null;
            packetParameters = null;
            response = null;
            command.Clear();
            tx.Clear();
            rx.Clear();
            mode = Mode.Standby;
            resetStatus = 2;
            errors = 1; // Reset-time HF_XOSC_START, before TCXO configuration.
            irq = 1U << 16;
        }

        // Input 0: NSS (active low). Input 1: RESET (active low).
        public void OnGPIO(int number, bool value)
        {
            if(number == 1)
            {
                if(!value) { Reset(); inReset = true; if(persistentBusy) { forceBusy = true; Busy.Set(); } }
                else if(inReset) { inReset = false; SetBusy(); }
                return;
            }
            if(number != 0 || inReset) return;
            if(!value && !selected)
            {
                selected = true;
                command.Clear();
                position = 0;
                readResponse = response != null;
                if(Busy.IsSet) { Unknown++; rejected = true; }
                else rejected = false;
            }
            else if(value && selected) FinishTransmission();
        }

        public byte Transmit(byte data)
        {
            if(!selected || inReset || rejected) return 0;
            if(readResponse)
            {
                if(data != 0) Unknown++;
                int index = position++ - 2; // Stat1 and Stat2 precede response data
                if(index == -2) return (byte)(4 | (IRQ.IsSet ? 1 : 0));
                if(index == -1) return (byte)((resetStatus << 4) | (byte)mode);
                return index >= 0 && index < response.Length ? response[index] : (byte)0;
            }
            command.Add(data);
            int indexInFrame = command.Count - 1;
            if(command.Count > 2 && command[0] == 0 && command[1] == 1)
            {
                if(data != 0) Unknown++;
                return rx.Count > 0 ? rx.Dequeue() : (byte)0;
            }
            byte[] status = { (byte)(((commandFailed ? 1 : 2) << 1) | (IRQ.IsSet ? 1 : 0)), (byte)((resetStatus << 4) | (byte)mode),
                              (byte)(irq >> 24), (byte)(irq >> 16), (byte)(irq >> 8), (byte)irq };
            return indexInFrame < status.Length ? status[indexInFrame] : (byte)0;
        }

        public void FinishTransmission()
        {
            if(!selected) return;
            selected = false;
            if(rejected) return;
            if(readResponse)
            {
                if(position != response.Length + 2) Unknown++;
                response = null;
                return;
            }
            if(command.Count < 2) { Unknown++; commandFailed = true; return; }
            int opcode = (command[0] << 8) | command[1];
            if(opcode == 0) return; // direct get-status clocks only
            if(opcode == 1) return; // direct FIFO read, consumed during transfer
            Commands++;
            commandFailed = false;
            switch(opcode)
            {
                // Driver-validation-only acknowledgements. No PRAM execution,
                // calibration or analogue RF behaviour is being simulated.
                case 0x0100: resetStatus = 0; break;
                case 0x0104: case 0x0105: case 0x012D: break;
                case 0x0111: errors = 0; break;
                case 0x0112: case 0x0113: case 0x0120: case 0x0122:
                case 0x0201: case 0x0202: case 0x0203: case 0x0206: case 0x0223:
                    break;
                case 0x0123:
                    Calibrations++;
                    if(failCalibration)
                    {
                        failCalibration = false;
                        errors = 0x8000;
                        irq |= (1U << 16) | (1U << 17);
                        UpdateIRQ();
                    }
                    break;
                case 0x0110: if(Length(2)) response = new byte[] { (byte)(errors >> 8), (byte)errors }; break;
                case 0x022A:
                    if(Length(2)) response = new byte[] { 0x11, (byte)rx.Count, 36, 80, 80, 0, 0, 0, 0 };
                    break;
                case 0x0101: if(Length(2)) response = new byte[] { 0xEE, 0x01 }; break; // synthetic lab version
                case 0x0128:
                    if(!Length(3)) break;
                    if(mode == Mode.Tx)
                    {
                        Aborted++;
                        Lr2021TestControl.Trace(endpointId, "ABORT", tx.ToArray(), "reason=standby");
                    }
                    operation.Enabled = false;
                    mode = Mode.Standby;
                    break;
                case 0x0200: if(Length(6)) frequency = Read32(2); break;
                case 0x0207: if(Length(3)) packetType = command[2]; break;
                case 0x0220:
                    if(Length(4)) modulation = command.GetRange(2, 2).ToArray();
                    break;
                case 0x0221:
                    if(Length(6)) packetParameters = command.GetRange(2, 4).ToArray();
                    break;
                case 0x0115:
                    if(Length(7) && command[2] == 5) { irqMask = Read32(3); UpdateIRQ(); }
                    break;
                case 0x0116:
                    if(Length(6)) { irq &= ~Read32(2); UpdateIRQ(); }
                    break;
                case 0x0117:
                    if(Length(2)) { response = Bytes(irq); irq = 0; UpdateIRQ(); }
                    break;
                case 0x011C: if(Length(2)) response = new byte[] { (byte)(rx.Count >> 8), (byte)rx.Count }; break;
                case 0x011D: if(Length(2)) response = new byte[] { (byte)(tx.Count >> 8), (byte)tx.Count }; break;
                case 0x011E: if(Length(2)) rx.Clear(); break;
                case 0x011F: if(Length(2)) tx.Clear(); break;
                case 0x0002:
                    if(command.Count < 3 || tx.Count + command.Count - 2 > 255) { Bad(); break; }
                    tx.AddRange(command.GetRange(2, command.Count - 2));
                    break;
                case 0x0212:
                    if(Length(2)) response = new byte[] { (byte)(rx.Count >> 8), (byte)rx.Count };
                    break;
                case 0x020C: case 0x020D:
                    if(opcode == 0x020D) TxRequests++;
                    if(!Length(5) || !Configured()) { Bad(); break; }
                    mode = opcode == 0x020C ? Mode.Rx : Mode.Tx;
                    uint timeout = (uint)((command[2] << 16) | (command[3] << 8) | command[4]);
                    // Zero timeout is unsupported; continuous RX gets a synthetic 60 s deadline.
                    if(timeout == 0) { Bad(); mode = Mode.Standby; break; }
                    if(mode == Mode.Tx && tx.Count == 0) { Bad(); mode = Mode.Standby; break; }
                    operation.Enabled = false;
                    operation.Value = 0;
                    // Synthetic TX delay (100 ms by default), NOT LoRa airtime.
                    ulong timeoutUs = Math.Max(1UL, timeout * 1000000UL / 32768UL);
                    txExpires = mode == Mode.Tx && timeoutUs < txDelayUs;
                    operation.Limit = mode == Mode.Tx ? Math.Min(txDelayUs, timeoutUs) : timeoutUs;
                    if(mode == Mode.Rx && timeout == 0xFFFFFF) operation.Limit = 60000000UL;
                    operation.Enabled = true;
                    if(mode == Mode.Rx && failRx)
                    {
                        failRx = false;
                        errors = 4; // Synthetic PLL_LOCK error during an operation.
                        irq |= 1U << 16;
                        UpdateIRQ();
                    }
                    if(mode == Mode.Rx && busyOnRx) { forceBusy = true; Busy.Set(); }
                    if(mode == Mode.Tx)
                        Lr2021TestControl.Trace(endpointId, "TX_START", tx.ToArray(), "frequency_hz=" + frequency + " to=" + (3 - endpointId));
                    break;
                default: Bad(); break;
            }
            SetBusy();
        }

        private bool Length(int count)
        {
            if(command.Count == count) return true;
            Bad();
            return false;
        }

        private void Bad() { Unknown++; commandFailed = true; }
        private bool Configured() { return frequency != 0 && packetType == 0 && modulation != null && packetParameters != null; }
        private uint Read32(int offset)
        {
            return ((uint)command[offset] << 24) | ((uint)command[offset + 1] << 16) |
                   ((uint)command[offset + 2] << 8) | command[offset + 3];
        }
        private byte[] Bytes(uint value) { return new byte[] { (byte)(value >> 24), (byte)(value >> 16), (byte)(value >> 8), (byte)value }; }

        private void SetBusy()
        {
            Busy.Set();
            busyTimer.Enabled = false;
            busyTimer.Value = 0;
            busyTimer.Enabled = !forceBusy;
        }

        private void Complete()
        {
            if(mode == Mode.Tx)
            {
                if(txExpires)
                {
                    Lr2021TestControl.Trace(endpointId, "TX_TIMEOUT", tx.ToArray(), "reason=synthetic_deadline");
                    mode = Mode.Standby;
                    irq |= Timeout;
                    UpdateIRQ();
                    return;
                }
                Lr2021Subset peer;
                if(dropNext)
                {
                    Dropped++; dropNext = false;
                    Lr2021TestControl.Trace(endpointId, "DROP", tx.ToArray(), "reason=injected");
                }
                else if(endpoints.TryGetValue(3 - endpointId, out peer) && peer.mode == Mode.Rx &&
                        peer.frequency == frequency && Equal(peer.modulation, modulation) &&
                        EqualPacket(peer.packetParameters, packetParameters))
                {
                    peer.rx.Clear();
                    for(int index = 0; index < tx.Count; index++)
                        peer.rx.Enqueue(corruptPackets && index == 0 ? (byte)(tx[index] ^ 0xFF) : tx[index]);
                    peer.operation.Enabled = false;
                    peer.mode = Mode.Standby;
                    peer.irq |= RxDone;
                    peer.UpdateIRQ();
                    Delivered++;
                    Lr2021TestControl.Trace(3 - endpointId, "RX", peer.rx.ToArray(), "from=" + endpointId + " frequency_hz=" + frequency);
                }
                else
                {
                    Dropped++;
                    Lr2021TestControl.Trace(endpointId, "DROP", tx.ToArray(), "reason=peer_not_receiving_or_config_mismatch");
                }
                mode = Mode.Standby;
                irq |= TxDone;
            }
            else if(mode == Mode.Rx)
            {
                mode = Mode.Standby; irq |= Timeout;
                Lr2021TestControl.Trace(endpointId, "RX_TIMEOUT", new byte[0], "reason=no_matching_delivery");
            }
            UpdateIRQ();
        }

        private static bool EqualPacket(byte[] a, byte[] b)
        {
            // Explicit headers carry actual payload length; receiver capacity
            // need not equal the sender's payload length.
            return a != null && b != null && a.Length == 4 && b.Length == 4 &&
                a[0] == b[0] && a[1] == b[1] && a[3] == b[3];
        }

        private static bool Equal(byte[] a, byte[] b)
        {
            if(a == null || b == null || a.Length != b.Length) return false;
            for(int i = 0; i < a.Length; i++) if(a[i] != b[i]) return false;
            return true;
        }
        private void UpdateIRQ() { IRQ.Set((irq & irqMask) != 0); }

        public uint Diagnostic(uint register)
        {
            switch(register)
            {
                case 0x38: return Unknown;
                case 0x3C: return Commands;
                case 0x40: return irq;
                case 0x44: return IRQ.IsSet ? 1U : 0U;
                case 0x48: return Delivered;
                case 0x4C: return (uint)rx.Count;
                case 0x50: return Dropped;
                case 0x54: return Aborted;
                case 0x58: return ready;
                case 0x64: return packetParameters == null ? 0U : packetParameters[2];
                case 0x68: return frequency;
                case 0x74: return Calibrations;
                case 0x78: return TxRequests;
            }
            return 0;
        }
        public void Fault(uint register, uint value)
        {
            if(register == 0x84) failRx = value != 0;
            if(register == 0x80) failCalibration = value != 0;
            if(register == 0x30) dropNext = value != 0;
            if(register == 0x34) { forceBusy = value != 0; busyTimer.Enabled = false; Busy.Set(forceBusy); }
            if(register == 0x58) ready = value;
            if(register == 0x6C) { Reset(); resetStatus = 1; }
            if(register == 0x70) { busyOnRx = value != 0; }
            if(register == 0x60) { persistentBusy = value != 0; forceBusy = persistentBusy; Busy.Set(forceBusy); }
        }
        public static Lr2021Subset Endpoint(int id)
        {
            Lr2021Subset result;
            return endpoints.TryGetValue(id, out result) ? result : null;
        }

        public GPIO Busy { get; private set; }
        public GPIO IRQ { get; private set; }
        public void SetTxDelayMicroseconds(ulong delay)
        {
            if(delay == 0 || delay > 1000000) throw new ArgumentOutOfRangeException("delay");
            txDelayUs = delay;
        }
        private ulong txDelayUs = 100000UL;
        public void SetCorruption(bool enabled) { corruptPackets = enabled; }
        private enum Mode { Standby = 1, Rx = 4, Tx = 5 }
        private const uint RxDone = 1U << 18, TxDone = 1U << 19, Timeout = 1U << 21;
        private readonly LimitTimer busyTimer, operation;
        private readonly int endpointId;
        private static readonly Dictionary<int, Lr2021Subset> endpoints = new Dictionary<int, Lr2021Subset>();
        private readonly List<byte> command = new List<byte>(), tx = new List<byte>();
        private readonly Queue<byte> rx = new Queue<byte>();
        private byte[] response, modulation, packetParameters;
        private uint frequency, irq, irqMask, ready;
        private int packetType, position;
        private byte resetStatus;
        private bool persistentBusy, busyOnRx, failCalibration, failRx;
        private ushort errors;
        private bool selected, readResponse, rejected, inReset, forceBusy, dropNext, commandFailed, corruptPackets, txExpires;
        private Mode mode;
        private uint Unknown, Commands, Delivered, Dropped, Aborted, Calibrations, TxRequests;
    }
}
