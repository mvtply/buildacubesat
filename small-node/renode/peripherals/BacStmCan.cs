// SPDX-License-Identifier: Apache-2.0
//
// Derived from Antmicro Renode's STMCAN peripheral (MIT licensed).
// Copyright (c) 2010-2025 Antmicro
// Copyright (c) 2011-2015 Realtime Embedded
//
// BAC CubeSat compatibility wrapper for Renode's STM32 bxCAN model.
//
// STM32 bxCAN comes out of reset with MCR.SLEEP set. Zephyr enters
// initialization by setting MCR.INRQ before it clears MCR.SLEEP. Real bxCAN
// acknowledges this transition, but Renode 1.16.1 only sets MSR.INAK when
// INRQ is set and SLEEP is already clear. Normalize that write before passing
// it to the upstream model.
//
// The upstream model also generates RDTR before filter evaluation assigns the
// filter match index. Zephyr uses that index to select the registered receive
// callback, so regenerate RDTR after matching. The rest of STMCAN (registers,
// filters, FIFOs and IRQs) remains unchanged.
//
// The upstream model completes every transmit request at once, as if another
// node always acknowledged. With Acknowledge set to false a transmit request
// stays pending in its mailbox instead, with its TME bit clear and no
// completion interrupt, as on a bus where nothing acknowledges. Setting it back
// to true sends the held frames one at a time, each at a register access of the
// CPU once the completion of the one before has been cleared, as on a bus where
// frames go out one after another. Zephyr's bxCAN interrupt clears RQCP0 with
// TSR |= RQCP0, which also clears RQCP1 and RQCP2 when they are set, so frames
// completing together lose their callbacks.
//
// STMCAN's interface methods are not virtual, so this subclass must hide them
// and explicitly reimplement IDoubleWordPeripheral and ICAN. Keep both CAN
// instances typed as BacStmCan; calls through a concrete STMCAN reference would
// bypass these compatibility methods.

using System;
using System.Reflection;

using Antmicro.Renode.Core.CAN;
using Antmicro.Renode.Peripherals.Bus;

namespace Antmicro.Renode.Peripherals.CAN
{
    public class BacStmCan : STMCAN, IDoubleWordPeripheral, ICAN
    {
        public BacStmCan(STMCAN master = null) : base(master)
        {
        }

        public bool Acknowledge { get; set; } = true;

        public new void WriteDoubleWord(long offset, uint value)
        {
            SendHeldFrame();
            var mailbox = MailboxOf(offset);
            if(mailbox >= 0 && !Acknowledge && (value & TransmitRequest) != 0)
            {
                heldRequests[mailbox] = value;
                return;
            }
            if(offset == TransmitStatusRegisterOffset)
            {
                for(var i = 0; i < MailboxCount; i++)
                {
                    if((value & (AbortRequest0 << (8 * i))) != 0)
                    {
                        heldRequests[i] = null;
                    }
                }
            }

            if(offset == MasterControlRegisterOffset && (value & InitializationRequest) != 0)
            {
                value &= ~SleepRequest;
            }

            base.WriteDoubleWord(offset, value);

            if(offset == MasterControlRegisterOffset)
            {
                sleepRequest = (value & SleepRequest) != 0;
                autoWakeUp = (value & AutoWakeUpMode) != 0;
            }
            else if(offset == BitTimingRegisterOffset)
            {
                loopbackMode = (value & LoopbackMode) != 0;
            }
        }

        public new void OnFrameReceived(CANMessageFrame message)
        {
            // Preserve STMCAN's wakeup/SCE handling and its loopback guard.
            // Only the normal receive path needs the corrected FMI ordering.
            if(sleepRequest || loopbackMode)
            {
                base.OnFrameReceived(message);
                if(sleepRequest && autoWakeUp)
                {
                    sleepRequest = false;
                }
                return;
            }

            for(var fifo = 0; fifo < FifoFiltersPrioritized.Length; fifo++)
            {
                var candidate = new CANMessage(message);
                if(!FilterCANMessage(fifo, candidate))
                {
                    continue;
                }

                // The upstream constructor generates RDTR before filter
                // matching assigns FilterMatchIndex. Regenerate it so Zephyr
                // dispatches the frame to the callback belonging to this
                // hardware filter rather than callback zero.
                candidate.GenerateRDTRRegister();
                ReceiveCANMessage(candidate);
            }

            RaiseFrameReceived(message);
        }

        uint IDoubleWordPeripheral.ReadDoubleWord(long offset)
        {
            SendHeldFrame();
            var value = base.ReadDoubleWord(offset);
            if(offset == TransmitStatusRegisterOffset)
            {
                for(var i = 0; i < MailboxCount; i++)
                {
                    if(heldRequests[i].HasValue)
                    {
                        value &= ~(TransmitMailboxEmpty0 << i);
                    }
                }
            }
            return value;
        }

        void IPeripheral.Reset()
        {
            Array.Clear(heldRequests, 0, MailboxCount);
            Reset();
        }

        void IDoubleWordPeripheral.WriteDoubleWord(long offset, uint value)
        {
            WriteDoubleWord(offset, value);
        }

        event Action<CANMessageFrame> ICAN.FrameSent
        {
            add { FrameSent += value; }
            remove { FrameSent -= value; }
        }

        void ICAN.OnFrameReceived(CANMessageFrame message)
        {
            OnFrameReceived(message);
        }

        private static int MailboxOf(long offset)
        {
            for(var i = 0; i < MailboxCount; i++)
            {
                if(offset == MailboxIdentifierOffset + MailboxStride * i)
                {
                    return i;
                }
            }
            return -1;
        }

        private void SendHeldFrame()
        {
            if(!Acknowledge || (base.ReadDoubleWord(TransmitStatusRegisterOffset) & RequestCompleted) != 0)
            {
                return;
            }
            for(var i = 0; i < MailboxCount; i++)
            {
                if(heldRequests[i].HasValue)
                {
                    var request = heldRequests[i].Value;
                    heldRequests[i] = null;
                    base.WriteDoubleWord(MailboxIdentifierOffset + MailboxStride * i, request);
                    return;
                }
            }
        }

        private void RaiseFrameReceived(CANMessageFrame message)
        {
            // C# only allows an event to be raised by its declaring type.
            // Preserve STMCAN's public diagnostic event while replacing its
            // non-virtual receive method by invoking the backing delegate.
            var callback = frameReceivedField.GetValue(this) as Action<int, byte[]>;
            callback?.Invoke((int)CANMessage.GetRIRFromCANMessageFrame(message), message.Data);
        }

        private const long MasterControlRegisterOffset = 0x0;
        private const long BitTimingRegisterOffset = 0x1C;
        private const long TransmitStatusRegisterOffset = 0x08;
        private const long MailboxIdentifierOffset = 0x180;
        private const long MailboxStride = 0x10;
        private const int MailboxCount = 3;
        private const uint TransmitRequest = 1u << 0;
        private const uint AbortRequest0 = 1u << 7;
        private const uint RequestCompleted = (1u << 0) | (1u << 8) | (1u << 16);
        private const uint TransmitMailboxEmpty0 = 1u << 26;
        private const uint InitializationRequest = 1u << 0;
        private const uint SleepRequest = 1u << 1;
        private const uint AutoWakeUpMode = 1u << 5;
        private const uint LoopbackMode = 1u << 30;

        private static readonly FieldInfo frameReceivedField = typeof(STMCAN).GetField(
            "FrameReceived", BindingFlags.Instance | BindingFlags.NonPublic);

        private bool sleepRequest = true;
        private bool autoWakeUp;
        private bool loopbackMode;
        private readonly uint?[] heldRequests = new uint?[MailboxCount];
    }
}
