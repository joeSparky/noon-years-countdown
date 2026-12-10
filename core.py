"""Pure scheduling logic, independent of Qt and Raspberry Pi hardware."""
from datetime import datetime, timedelta
import math


def next_target(now):
    noon = now.replace(hour=12, minute=0, second=0, microsecond=0)
    return noon if now <= noon else noon + timedelta(days=1)


def advance_target(now, target):
    """Consume an elapsed noon once, without firing after a clock jump."""
    if now < target:
        return target, False
    following_noon = next_target(now) if now > target else target + timedelta(days=1)
    return following_noon, now - target < timedelta(seconds=1)


def format_remaining(seconds):
    seconds = max(0, math.ceil(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
