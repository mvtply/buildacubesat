// SPDX-License-Identifier: Apache-2.0
// TI INA219 for the Zephyr ti,ina219 driver. Conversions complete instantly.

using System;

using Antmicro.Renode.Logging;
using Antmicro.Renode.Peripherals.I2C;

namespace Antmicro.Renode.Peripherals.Sensors
{
    public class BacIna219 : II2CPeripheral
    {
        public BacIna219(decimal shuntOhms = 0.02m)
        {
            ShuntOhms = shuntOhms;
            Reset();
        }

        public void Reset()
        {
            pointer = 0;
            configuration = DefaultConfiguration;
            calibration = 0;
            shunt = 0;
            bus = 0;
            current = 0;
            power = 0;
            conversionReady = false;
            overflow = false;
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
                WriteConfiguration(value);
                break;
            case Register.Calibration:
                // FS0 is void and reads 0
                calibration = (ushort)(value & 0xFFFE);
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

        public decimal ShuntOhms { get; set; }

        public decimal BusVoltage { get; set; }

        public decimal Current { get; set; }

        private void WriteConfiguration(ushort value)
        {
            if((value & ResetBit) != 0)
            {
                Reset();
                return;
            }
            configuration = value;
            conversionReady = false;
            if(Measures)
            {
                Convert();
            }
        }

        private ushort ReadRegister()
        {
            if(Continuous && pointer >= (byte)Register.ShuntVoltage && pointer <= (byte)Register.Current)
            {
                Convert();
            }

            switch((Register)pointer)
            {
            case Register.Configuration:
                return configuration;
            case Register.ShuntVoltage:
                return (ushort)shunt;
            case Register.BusVoltage:
                return (ushort)((bus << 3) | (conversionReady ? 0x2 : 0) | (overflow ? 0x1 : 0));
            case Register.Power:
                // the datasheet clears CNVR on a POWER read
                conversionReady = false;
                return power;
            case Register.Current:
                return (ushort)current;
            case Register.Calibration:
                return calibration;
            default:
                this.Log(LogLevel.Warning, "Read of undefined register 0x{0:X2}", pointer);
                return 0;
            }
        }

        private void Convert()
        {
            var mode = configuration & 0x7;
            if((mode & 0x1) != 0)
            {
                var limit = 4000 << ((configuration >> 11) & 0x3);
                shunt = (short)Clamp(Round(Current * ShuntOhms / ShuntLsb), -limit, limit);
            }
            if((mode & 0x2) != 0)
            {
                var limit = (configuration & BusRange32V) != 0 ? 8000 : 4000;
                bus = (int)Clamp(Round(BusVoltage / BusLsb), 0, limit);
            }

            var rawCurrent = (long)shunt * calibration / 4096;
            // POWER is unsigned: magnitude of the current times the bus voltage
            var rawPower = Math.Abs(rawCurrent) * bus / 5000;
            overflow = rawCurrent > short.MaxValue || rawCurrent < short.MinValue || rawPower > ushort.MaxValue;
            current = (short)Clamp(rawCurrent, short.MinValue, short.MaxValue);
            power = (ushort)Math.Min(rawPower, ushort.MaxValue);
            conversionReady = true;
        }

        private static long Round(decimal value)
        {
            return (long)Math.Round(value, MidpointRounding.AwayFromZero);
        }

        private static long Clamp(long value, long min, long max)
        {
            return Math.Max(min, Math.Min(max, value));
        }

        private bool Measures
        {
            get { return (configuration & 0x3) != 0; }
        }

        private bool Continuous
        {
            get { return Measures && (configuration & 0x4) != 0; }
        }

        private byte pointer;
        private ushort configuration;
        private ushort calibration;
        private short shunt;
        private int bus;
        private short current;
        private ushort power;
        private bool conversionReady;
        private bool overflow;

        private const ushort DefaultConfiguration = 0x399F;
        private const ushort ResetBit = 0x8000;
        private const ushort BusRange32V = 0x2000;
        private const decimal ShuntLsb = 0.00001m;
        private const decimal BusLsb = 0.004m;

        private enum Register : byte
        {
            Configuration = 0x00,
            ShuntVoltage = 0x01,
            BusVoltage = 0x02,
            Power = 0x03,
            Current = 0x04,
            Calibration = 0x05,
        }
    }
}
