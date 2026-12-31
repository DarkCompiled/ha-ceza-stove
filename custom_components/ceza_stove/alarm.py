"""Interpret the alarm code reported by the stove."""

ALARM_DESCRIPTIONS = {
    0: "no_alarm",
    1: "ignition_failure",
    2: "flame_extinguished",
    3: "pellet_hopper_overtemperature",
    4: "smoke_overtemperature",
    5: "smoke_pressure",
    6: "combustion_airflow",
    7: "door_open",
    8: "smoke_extractor_failure",
}


def parse_alarm_code(value: str | None) -> int | None:
    """Return a non-negative alarm code, or None for an invalid reading."""
    if value is None or not value.isascii() or not value.isdigit():
        return None
    try:
        return int(value)
    except ValueError:
        return None


def alarm_description(value: str | None) -> str | None:
    """Return a translation key for the reported alarm."""
    code = parse_alarm_code(value)
    if code is None:
        return None
    return ALARM_DESCRIPTIONS.get(code, "other")


def alarm_active(value: str | None) -> bool | None:
    """Return whether a valid alarm code indicates an alarm."""
    code = parse_alarm_code(value)
    return None if code is None else code != 0
