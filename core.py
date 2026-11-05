"""Pure scheduling logic, independent of Qt and Raspberry Pi hardware."""
from datetime import datetime
import math


def target_for_year(year, settings):
    return datetime(year, settings.month, settings.day,
                    settings.hour, settings.minute, settings.second)


def next_target(now, settings):
    target = target_for_year(now.year, settings)
    return target if now <= target else target_for_year(now.year + 1, settings)


def format_remaining(seconds):
    seconds = max(0, math.ceil(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
