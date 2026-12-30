# SPDX-License-Identifier: Apache-2.0
"""Firmware expectations and Renode settings shared by scenario and checker.

These describe already-built images; selecting a profile never configures
firmware or chooses the radio air-interface settings tracked in #207.
"""

from dataclasses import dataclass


DEFAULT_CHECKS = frozenset({"heartbeat", "housekeeping", "time"})


@dataclass(frozen=True)
class FirmwareProfile:
    slots: tuple[str, ...]
    platform: str
    performance_mips: int
    uart: str
    checks: frozenset[str]

    def __post_init__(self):
        # Heartbeat currently supplies node readiness and SBC decode evidence.
        if "heartbeat" not in self.checks or not self.checks <= DEFAULT_CHECKS:
            raise ValueError("profiles require heartbeat and only supported checks")


PROFILES = {
    "eps": FirmwareProfile(
        slots=("eps",), platform="eps_stm32f405", performance_mips=72,
        uart="uart4", checks=DEFAULT_CHECKS,
    ),
    "radio": FirmwareProfile(
        slots=("mcu1", "mcu2"), platform="micromod_stm32f405", performance_mips=168,
        uart="usart1", checks=DEFAULT_CHECKS,
    ),
    "radio-forward": FirmwareProfile(
        slots=("mcu1", "mcu2"), platform="micromod_stm32f405", performance_mips=168,
        uart="usart1", checks=DEFAULT_CHECKS,
    ),
}


def get_profile(name, slot):
    try:
        profile = PROFILES[name]
    except (KeyError, TypeError):
        raise ValueError(f"unsupported firmware profile {name!r}") from None
    if slot not in profile.slots:
        raise ValueError(f"profile {name!r} does not support slot {slot!r}")
    return profile
