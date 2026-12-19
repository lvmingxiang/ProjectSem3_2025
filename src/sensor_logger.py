"""Raspberry Pi data logger: DHT22 (air temperature/humidity) + soil probe.

Hardware
--------
DHT22                 Raspberry Pi
  VCC  -> 3V3           data -> GPIO4 (physical pin 7)
  GND  -> GND           (10 kOhm pull-up between VCC and data)

Capacitive soil moisture sensor -> MCP3008 ADC -> SPI
  probe VCC -> 3V3, GND -> GND, AOUT -> CH0
  MCP3008: CLK=GPIO11, DOUT=GPIO9, DIN=GPIO10, CS=GPIO8, VDD/VREF=3V3

Run
---
    # on the Pi, every 30 minutes via cron
    */30 * * * * cd /home/pi/ProjectSem3_2025 && /usr/bin/python3 -m src.sensor_logger --once

    # or as a long-running loop
    python -m src.sensor_logger --loop

    # on a laptop without hardware (assignment fallback)
    python -m src.sensor_logger --simulate --loop
"""
from __future__ import annotations

import argparse
import csv
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import config as cfg


# --------------------------------------------------------------------------- #
# Hardware back-ends
# --------------------------------------------------------------------------- #
class PiSensors:
    """Thin, dependency-light wrapper around the two sensors."""

    def __init__(self) -> None:
        import adafruit_dht  # noqa: PLC0415 - optional hardware dependency
        import board
        import busio
        import digitalio
        from adafruit_mcp3xxx.analog_in import AnalogIn
        from adafruit_mcp3xxx.mcp3008 import MCP3008

        self._dht = adafruit_dht.DHT22(getattr(board, f"D{cfg.DHT_PIN}"))
        spi = busio.SPI(clock=board.SCK, MOSI=board.MOSI, MISO=board.MISO)
        cs = digitalio.DigitalInOut(getattr(board, f"D{cfg.ADC_CS}"))
        self._adc = MCP3008(spi, cs)
        self._chan = AnalogIn(self._adc, cfg.ADC_CHANNEL)

    def read(self) -> dict[str, float]:
        temperature = humidity = None
        for _ in range(5):                      # DHT22 reads fail sometimes
            try:
                temperature = self._dht.temperature
                humidity = self._dht.humidity
                if temperature is not None and humidity is not None:
                    break
            except RuntimeError:
                pass
            time.sleep(2.0)
        if temperature is None or humidity is None:
            raise RuntimeError("DHT22 returned no data after 5 attempts")

        raw = self._chan.value >> 6           # MCP3008 is 16-bit; calibration is 10-bit
        soil = soil_percent(raw)
        return {
            cfg.COL_TEMP: round(float(temperature), 2),
            cfg.COL_HUM: round(float(humidity), 2),
            cfg.COL_SOIL: round(soil, 2),
        }

    def close(self) -> None:
        self._dht.exit()


def soil_percent(raw_value: int | float, dry: int = cfg.SOIL_DRY_RAW,
                 wet: int = cfg.SOIL_WET_RAW) -> float:
    """Linear calibration of the raw ADC reading to 0-100 % volumetric water."""
    percent = (dry - float(raw_value)) * 100.0 / (dry - wet)
    return max(0.0, min(100.0, percent))


class SimulatedSensors:
    """Deterministic-ish sensor emulator used for tests and the fallback path."""

    def __init__(self) -> None:
        self._soil = 55.0
        self._t0 = time.time()

    def read(self) -> dict[str, float]:
        hour = datetime.now().hour + datetime.now().minute / 60
        import math

        temperature = 22.5 + 3.2 * math.sin(2 * math.pi * (hour - 9) / 24)
        temperature += random.gauss(0, 0.2)
        self._soil = max(3.0, self._soil - random.uniform(0.05, 0.15))
        humidity = 66 - 7.5 * math.sin(2 * math.pi * (hour - 9) / 24) + random.gauss(0, 0.7)
        return {
            cfg.COL_TEMP: round(temperature, 2),
            cfg.COL_HUM: round(max(20.0, min(95.0, humidity)), 2),
            cfg.COL_SOIL: round(self._soil, 2),
        }

    def close(self) -> None:
        pass


class DigitalSoilSensors:
    """FC-28 digital output (DO) only: records wet/dry as 100 / 0 percent.

    Temperature and humidity are left empty because this minimal setup has no
    DHT22.  Use it when only the soil comparator board is available.
    """

    def __init__(self, pin: int = cfg.SOIL_DIGITAL_PIN,
                 wet_level: int = cfg.SOIL_DIGITAL_WET_LEVEL) -> None:
        from gpiozero import Button

        self._sensor = Button(pin, pull_up=False)
        self._wet_level = wet_level

    def read(self) -> dict:
        level = 1 if self._sensor.is_pressed else 0
        soil = 100.0 if level == self._wet_level else 0.0
        return {
            cfg.COL_TEMP: "",
            cfg.COL_HUM: "",
            cfg.COL_SOIL: soil,
        }

    def close(self) -> None:
        self._sensor.close()


# --------------------------------------------------------------------------- #
# CSV persistence (append-safe, survives a power cut)
# --------------------------------------------------------------------------- #
FIELDNAMES = [cfg.COL_TIME, cfg.COL_TEMP, cfg.COL_HUM, cfg.COL_SOIL]


def append_row(path: Path, row: dict[str, float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def take_reading(sensors, path: Path) -> dict[str, float]:
    row = {cfg.COL_TIME: datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")}
    try:
        row.update(sensors.read())
    except Exception as exc:  # keep the logger alive, but leave a trace
        print(f"[logger] sensor error: {exc!r}")
        return row
    append_row(path, row)
    print(f"[logger] {row}")
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=cfg.RAW_CSV)
    parser.add_argument("--interval", type=int, default=cfg.SAMPLE_INTERVAL_MIN,
                        help="minutes between samples")
    parser.add_argument("--loop", action="store_true", help="keep sampling forever")
    parser.add_argument("--once", action="store_true", help="take a single sample")
    parser.add_argument("--simulate", action="store_true", help="no hardware attached")
    parser.add_argument("--digital-soil", action="store_true",
                        help="read only the FC-28 DO level on GPIO17 (no DHT22/MCP3008)")
    args = parser.parse_args()

    if args.simulate:
        sensors = SimulatedSensors()
    elif args.digital_soil:
        sensors = DigitalSoilSensors()
    else:
        sensors = PiSensors()
    try:
        while True:
            take_reading(sensors, args.out)
            if args.once or not args.loop:
                break
            time.sleep(args.interval * 60)
    except KeyboardInterrupt:
        print("[logger] stopped by user")
    finally:
        sensors.close()


if __name__ == "__main__":
    main()
