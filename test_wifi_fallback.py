import unittest
from unittest.mock import patch

from wifi_fallback import WifiFallback, saved_wifi_profiles


class WifiFallbackTests(unittest.TestCase):
    def setUp(self):
        self.fallback = WifiFallback()
        self.profiles = {"first": "Museum Wi-Fi", "second": "Backup: Phone"}

    @patch("wifi_fallback.nmcli")
    def test_reads_ssids_and_priority_from_saved_profiles(self, nmcli):
        nmcli.side_effect = [
            "second:wifi:0\nwired:ethernet:0\nfirst:wifi:10",
            "Museum Wi-Fi", "Backup: Phone",
        ]
        self.assertEqual(list(saved_wifi_profiles().items()), list(self.profiles.items()))

    @patch("wifi_fallback.nmcli", return_value="Museum Wi-Fi")
    def test_absent_alternate_leaves_current_connection_up(self, nmcli):
        self.fallback.look_for_alternate(self.profiles, "first", "Waiting")
        self.assertEqual(self.fallback.message, "Waiting\nLooking for Backup: Phone")
        self.assertEqual(nmcli.call_count, 1)

    @patch("wifi_fallback.nmcli", side_effect=["Backup: Phone", ""])
    def test_visible_alternate_activates_saved_uuid(self, nmcli):
        self.fallback.look_for_alternate(self.profiles, "first", "Waiting")
        nmcli.assert_called_with("--wait", "12", "connection", "up", "uuid", "second",
                                 timeout=15)

    @patch("wifi_fallback.nmcli", return_value="Backup: Phone")
    def test_stop_during_scan_prevents_activation(self, nmcli):
        self.fallback.stop.set()
        self.fallback.look_for_alternate(self.profiles, "first", "Waiting")
        self.assertEqual(nmcli.call_count, 1)
