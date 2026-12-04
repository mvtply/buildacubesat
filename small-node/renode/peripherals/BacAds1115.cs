// SPDX-License-Identifier: Apache-2.0
// TI ADS1115 for the Zephyr ti,ads1115 driver. Conversions complete instantly, so OS always reads 1.

using System;

using Antmicro.Renode.Logging;
using Antmicro.Renode.Peripherals.I2C;

namespace Antmicro.Renode.Peripherals.Sensors
{
    public class BacAds1115 : II2CPeripheral
    {
        public BacAds1115()
        {
            Reset();
        }

        public void Reset()
        {
            pointer = 0;
            configuration = DefaultConfiguration;
            lowThreshold = 0x8000;
            highThreshold = 0x7FFF;
            conversion = 0;
        }

        public void Write(byte[] data)
        {
            if(data.Length == 0)
            {
                return;
            }
            pointer = (byte)(data[0] & 0x3);
            if(data.Length < 3)
            {
                return;
            }

            var value = (ushort)((data[1] << 8) | data[2]);
            switch((Register)pointer)
            {
            case Register.Configuration:
                configuration = (ushort)(value & ~StartBit);
                if((value & StartBit) != 0 || !SingleShot)
                {
                    Convert();
                }
                break;
            case Register.LowThreshold:
                lowThreshold = value;
                break;
            case Register.HighThreshold:
                highThreshold = value;
                break;
            default:
                this.Log(LogLevel.Warning, "Write of 0x{0:X4} to the conversion register ignored", value);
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

        public decimal AIN0 { get; set; }

        public decimal AIN1 { get; set; }

        public decimal AIN2 { get; set; }

        public decimal AIN3 { get; set; }

        private ushort ReadRegister()
        {
            switch((Register)pointer)
            {
            case Register.Conversion:
                if(!SingleShot)
                {
                    Convert();
                }
                return (ushort)conversion;
            case Register.Configuration:
                return (ushort)(configuration | StartBit);
            case Register.LowThreshold:
                return lowThreshold;
            default:
                return highThreshold;
            }
        }

        private void Convert()
        {
            var fullScale = FullScale[(configuration >> 9) & 0x7];
            var code = Math.Round(Input((configuration >> 12) & 0x7) / fullScale * 32768m, MidpointRounding.AwayFromZero);
            conversion = (short)Math.Max(short.MinValue, Math.Min(short.MaxValue, code));
        }

        private decimal Input(int mux)
        {
            switch(mux)
            {
            case 0:
                return AIN0 - AIN1;
            case 1:
                return AIN0 - AIN3;
            case 2:
                return AIN1 - AIN3;
            case 3:
                return AIN2 - AIN3;
            case 4:
                return AIN0;
            case 5:
                return AIN1;
            case 6:
                return AIN2;
            default:
                return AIN3;
            }
        }

        private bool SingleShot
        {
            get { return (configuration & SingleShotBit) != 0; }
        }

        private byte pointer;
        private ushort configuration;
        private ushort lowThreshold;
        private ushort highThreshold;
        private short conversion;

        private const ushort DefaultConfiguration = 0x0583;
        private const ushort StartBit = 0x8000;
        private const ushort SingleShotBit = 0x0100;

        private static readonly decimal[] FullScale = { 6.144m, 4.096m, 2.048m, 1.024m, 0.512m, 0.256m, 0.256m, 0.256m };

        private enum Register : byte
        {
            Conversion = 0x00,
            Configuration = 0x01,
            LowThreshold = 0x02,
            HighThreshold = 0x03,
        }
    }
}
