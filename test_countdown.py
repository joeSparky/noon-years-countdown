import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

from core import advance_target, next_target, format_remaining
from countdown import Settings, Pulse


class CountdownTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings.load(Path(__file__).with_name("config.ini"))

    def test_before_at_and_after_noon(self):
        noon = datetime(2026, 12, 31, 12)
        self.assertEqual(next_target(datetime(2026, 12, 31, 11, 59, 59)), noon)
        self.assertEqual(next_target(noon), noon)
        self.assertEqual(next_target(datetime(2026, 12, 31, 12, 0, 1)),
                         datetime(2027, 1, 1, 12))

    def test_noon_is_consumed_once(self):
        noon = datetime(2026, 12, 31, 12)
        tomorrow = datetime(2027, 1, 1, 12)
        target, celebrate = advance_target(noon.replace(microsecond=50000), noon)
        self.assertEqual((target, celebrate), (tomorrow, True))
        self.assertEqual(advance_target(noon, target), (tomorrow, False))

    def test_clock_jump_past_noon_does_not_fire_late(self):
        target = datetime(2026, 12, 31, 12)
        now = datetime(2027, 1, 2, 13)
        self.assertEqual(advance_target(now, target), (datetime(2027, 1, 3, 12), False))

    def test_display_rounding_and_large_hours(self):
        self.assertEqual(format_remaining(0.1), "00:00:01")
        self.assertEqual(format_remaining(-1), "00:00:00")
        self.assertEqual(format_remaining(3600 * 8760 + 61), "8760:01:01")

    def test_pulse_duration_overlap_and_cleanup(self):
        pulse = Pulse(self.settings, mock=True)
        device = Mock()
        pulse.device = device
        start = time.monotonic()
        self.assertTrue(pulse.trigger())
        self.assertFalse(pulse.trigger())
        pulse.worker.join(timeout=2)
        duration = time.monotonic() - start
        self.assertGreaterEqual(duration, 0.24)
        self.assertLess(duration, 1.5)
        device.on.assert_called_once()
        device.off.assert_called_once()
        pulse.close()
        device.close.assert_called_once()
        pulse.close()  # Safe to call again at application teardown.
        self.assertFalse(pulse.trigger())

    def test_shutdown_cancels_pulse(self):
        pulse = Pulse(self.settings, mock=True)
        pulse.trigger()
        pulse.close()
        self.assertFalse(pulse.worker.is_alive())


if __name__ == "__main__":
    unittest.main()
