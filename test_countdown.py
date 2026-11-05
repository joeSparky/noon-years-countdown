import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

from core import next_target, format_remaining
from countdown import Settings, Pulse


class CountdownTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings.load(Path(__file__).with_name("config.ini"))

    def test_before_at_and_after_noon(self):
        for now, year in ((datetime(2026, 12, 31, 11, 59, 59), 2026),
                          (datetime(2026, 12, 31, 12), 2026),
                          (datetime(2026, 12, 31, 12, 0, 1), 2027)):
            self.assertEqual(next_target(now, self.settings), datetime(year, 12, 31, 12))

    def test_display_rounding_and_large_hours(self):
        self.assertEqual(format_remaining(0.1), "00:00:01")
        self.assertEqual(format_remaining(-1), "00:00:00")
        self.assertEqual(format_remaining(3600 * 8760 + 61), "8760:01:01")

    def test_invalid_annual_date(self):
        config = Path(__file__).with_name("config.ini").read_text()
        invalid = config.replace("month = 12", "month = 2").replace("day = 31", "day = 29")
        def read_invalid(parser, *_args, **_kwargs):
            parser.read_string(invalid)
            return ["bad.ini"]
        with patch("configparser.ConfigParser.read", read_invalid):
            with self.assertRaises(ValueError):
                Settings.load("bad.ini")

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
