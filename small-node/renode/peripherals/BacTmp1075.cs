// SPDX-License-Identifier: Apache-2.0
// TI TMP1075 for the Zephyr ti,tmp112 driver: 12-bit left-justified two's complement, 0.0625 C per LSB.

using System;

using Antmicro.Renode.Logging;
using Antmicro.Renode.Peripherals.I2C;
using Antmicro.Renode.Peripherals.Sensor;

namespace Antmicro.Renode.Peripherals.Sensors
{
    public class BacTmp1075 : II2CPeripheral, ITemperatureSensor
    {
        public BacTmp1075()
        {
            Reset();
        }

        public void Reset()
        {
            pointer = 0;
            configuration = 0x00FF;
            lowLimit = 0x4B00;
            highLimit = 0x5000;
        }

        public void Write(byte[] data)
        {
            if(data.Length == 0)
            {
                return;
            }
            pointer = data[0];
            if(data.Length < 3)
            {
                return;
            }

            var value = (ushort)((data[1] << 8) | data[2]);
            switch((Register)pointer)
            {
            case Register.Configuration:
                configuration = value;
                break;
            case Register.LowLimit:
                lowLimit = value;
                break;
            case Register.HighLimit:
                highLimit = value;
                break;
            default:
                this.Log(LogLevel.Warning, "Write of 0x{0:X4} to read-only register 0x{1:X2} ignored", value, pointer);
                break;
            }
        }

        public byte[] Read(int count = 1)
        {
            var value = ReadRegister();
            var result = new byte[Math.Max(count, 2)];
            for(var i = 0; i < result.Length; i++)
            {
                result[i] = (byte)(i % 2 == 0 ? value >> 8 : value);
            }
            return result;
        }

        public void FinishTransmission()
        {
        }

        public decimal Temperature { get; set; }

        private ushort ReadRegister()
        {
            switch((Register)pointer)
            {
            case Register.Temperature:
                var counts = Math.Round(Temperature / 0.0625m, MidpointRounding.AwayFromZero);
                return (ushort)((short)Math.Max(-2048m, Math.Min(2047m, counts)) << 4);
            case Register.Configuration:
                return configuration;
            case Register.LowLimit:
                return lowLimit;
            case Register.HighLimit:
                return highLimit;
            case Register.DeviceId:
                return 0x7500;
            default:
                this.Log(LogLevel.Warning, "Read of undefined register 0x{0:X2}", pointer);
                return 0;
            }
        }

        private byte pointer;
        private ushort configuration;
        private ushort lowLimit;
        private ushort highLimit;

        private enum Register : byte
        {
            Temperature = 0x00,
            Configuration = 0x01,
            LowLimit = 0x02,
            HighLimit = 0x03,
            DeviceId = 0x0F,
        }
    }
}
