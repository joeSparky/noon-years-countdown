"""Switch between two saved NetworkManager Wi-Fi profiles during startup."""
import logging
import os
import subprocess
import threading
import time


def nmcli(*args, timeout=8):
    result = subprocess.run(
        ["nmcli", *args], capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=timeout, check=True,
        env={**os.environ, "LC_ALL": "C.UTF-8"},
    )
    return result.stdout.rstrip("\n")


def saved_wifi_profiles():
    rows = nmcli("-t", "-f", "UUID,TYPE,AUTOCONNECT-PRIORITY", "connection", "show")
    profiles = {}
    ordered = sorted((row.split(":") for row in rows.splitlines()),
                     key=lambda fields: int(fields[2]), reverse=True)
    for uuid, kind, _ in ordered:
        if kind in ("wifi", "802-11-wireless"):
            ssid = nmcli("-g", "802-11-wireless.ssid", "--escape", "no",
                         "connection", "show", "uuid", uuid)
            if ssid:
                profiles[uuid] = ssid
    return profiles


def active_wifi_profile(profiles):
    active = nmcli("-g", "UUID", "connection", "show", "--active").splitlines()
    return next((uuid for uuid in active if uuid in profiles), None)


class WifiFallback(threading.Thread):
    """Keep nmcli calls off the GUI thread while NTP polling continues."""

    def __init__(self, poll_seconds=5, sync_window=60):
        super().__init__(daemon=True)
        self.stop = threading.Event()
        self.message = "Waiting for time sync…"
        self.poll_seconds = poll_seconds
        self.sync_window = sync_window

    def run(self):
        try:
            profiles = saved_wifi_profiles()
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            logging.warning("Wi-Fi fallback unavailable: %s", exc)
            return
        if len(profiles) != 2 or len(set(profiles.values())) != 2:
            logging.info("Wi-Fi fallback requires two profiles with distinct SSIDs")
            return

        preferred_ssid = next(iter(profiles.values()))
        self.message = f"Waiting for {preferred_ssid}"
        current = None
        deadline = time.monotonic() + self.sync_window
        while not self.stop.is_set():
            try:
                active = active_wifi_profile(profiles)
                now = time.monotonic()
                if active != current:
                    current = active
                    deadline = now + self.sync_window

                ssid = profiles.get(current, preferred_ssid)
                waiting = f"Waiting for {ssid}"
                if now >= deadline:
                    self.look_for_alternate(profiles, current, waiting)
                else:
                    self.message = waiting
            except (OSError, subprocess.SubprocessError) as exc:
                logging.warning("Wi-Fi fallback attempt failed: %s", exc)

            self.stop.wait(self.poll_seconds)

    def look_for_alternate(self, profiles, current, waiting):
        candidates = [uuid for uuid in profiles if uuid != current]
        self.message = waiting + "\nLooking for " + " or ".join(profiles[uuid] for uuid in candidates)
        visible = nmcli("-t", "-f", "SSID", "--escape", "no",
                        "device", "wifi", "list", "--rescan", "yes").splitlines()
        for uuid in candidates:
            ssid = profiles[uuid]
            if ssid in visible and not self.stop.is_set():
                self.message = f"Joining {ssid}"
                nmcli("--wait", "12", "connection", "up", "uuid", uuid, timeout=15)
                return
