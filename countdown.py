#!/usr/bin/env python3
"""Fullscreen local-time Noon Years countdown. See README.md."""
import argparse
import configparser
from dataclasses import dataclass
from datetime import datetime
import logging
from pathlib import Path
import signal
import sys
import threading
import time

from core import advance_target, next_target, format_remaining


@dataclass
class Settings:
    celebration_seconds: float
    sync_poll_seconds: float
    pin: int
    pulse_ms: int
    active_high: bool

    @classmethod
    def load(cls, path):
        c = configparser.ConfigParser(interpolation=None)
        if not c.read(path, encoding="utf-8"):
            raise ValueError(f"Cannot read configuration: {path}")
        s = cls(c.getfloat("countdown", "celebration_seconds"),
                c.getfloat("time", "sync_poll_seconds"),
                c.getint("gpio", "pin"), c.getint("gpio", "pulse_ms"),
                c.getboolean("gpio", "active_high"))
        if not (0 <= s.pin <= 27 and 1 <= s.pulse_ms <= 10000):
            raise ValueError("GPIO pin must be 0–27; pulse_ms must be 1–10000")
        if s.celebration_seconds <= 0 or s.sync_poll_seconds < 1:
            raise ValueError("Celebration must be positive; sync polling must be >= 1 second")
        return s


class Pulse:
    """Separate worker gives pulse timing independence from GUI redraws."""
    def __init__(self, settings, mock=False):
        self.settings = settings
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.worker = None
        self.device = None
        if not mock:
            from gpiozero import OutputDevice
            self.device = OutputDevice(settings.pin, active_high=settings.active_high,
                                       initial_value=False)

    def trigger(self):
        if self.stop.is_set() or not self.lock.acquire(blocking=False):
            return False
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()
        return True

    def _run(self):
        try:
            logging.info("GPIO pulse: %s ms", self.settings.pulse_ms)
            if self.device:
                self.device.on()
            self.stop.wait(self.settings.pulse_ms / 1000)
        except Exception:
            logging.exception("GPIO pulse failed")
        finally:
            try:
                if self.device:
                    self.device.off()
            finally:
                self.lock.release()

    def close(self):
        self.stop.set()
        if self.worker:
            self.worker.join()
        if self.device:
            self.device.off()
            self.device.close()
            self.device = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path,
                        default=Path(__file__).with_name("config.ini"))
    parser.add_argument("--windowed", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        settings = Settings.load(args.config)
        pulse = Pulse(settings)
    except Exception as exc:
        parser.exit(1, f"Startup failed: {exc}\n")
    try:
        from PyQt6.QtCore import Qt, QTimer, QProcess
        from PyQt6.QtGui import QFont, QFontMetrics
        from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

        class Window(QWidget):
            def __init__(self):
                super().__init__()
                self.setWindowTitle("Noon Years Countdown")
                self.setStyleSheet("background:#080d18; color:#f3f7ff;")
                self.target = None
                self.celebration_until = None
                self.synced = False
                self.title = QLabel("NOON YEARS COUNTDOWN")
                self.display = QLabel("Waiting for time sync…")
                self.status = QLabel("")
                self.help = QLabel("F: test pulse    Esc: exit")
                layout = QVBoxLayout(self)
                layout.setContentsMargins(30, 30, 30, 30)
                for widget, stretch in ((self.title, 1), (self.display, 5),
                                        (self.status, 1), (self.help, 1)):
                    widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    layout.addWidget(widget, stretch)
                self.title.setFont(QFont("DejaVu Sans", 24))
                self.status.setFont(QFont("DejaVu Sans", 16))
                self.help.setFont(QFont("DejaVu Sans", 12))
                self.process = QProcess(self)
                self.process.finished.connect(self.sync_finished)
                self.process.errorOccurred.connect(lambda _: self.status.setText(
                    "Cannot check time sync. Check timedatectl / network; Esc exits."))
                self.sync_timeout = QTimer(self)
                self.sync_timeout.setSingleShot(True)
                self.sync_timeout.timeout.connect(self.process.kill)
                self.sync_timer = QTimer(self)
                self.sync_timer.timeout.connect(self.check_sync)
                self.sync_timer.start(int(settings.sync_poll_seconds * 1000))
                self.timer = QTimer(self)
                self.timer.timeout.connect(self.tick)
                self.timer.start(50)
                self.check_sync()
                self.tick()

            def check_sync(self):
                if self.synced or self.process.state() != QProcess.ProcessState.NotRunning:
                    return
                self.process.start("timedatectl", ["show", "--property=NTPSynchronized", "--value"])
                self.sync_timeout.start(3000)

            def sync_finished(self, exit_code, _status):
                self.sync_timeout.stop()
                answer = bytes(self.process.readAllStandardOutput()).decode().strip()
                if exit_code == 0 and answer == "yes":
                    self.synced = True
                    self.sync_timer.stop()
                    logging.info("System time synchronized")
                else:
                    self.status.setText("Waiting for NTP synchronization — check network and time settings")

            def set_display(self, text):
                self.display.setText(text)
                font = QFont("DejaVu Sans Mono", 10, QFont.Weight.Bold)
                for size in range(240, 9, -2):
                    font.setPointSize(size)
                    metrics = QFontMetrics(font)
                    if (metrics.horizontalAdvance(text) <= self.display.width() - 10
                            and metrics.height() <= self.display.height() - 10):
                        break
                self.display.setFont(font)

            def celebrate(self):
                if self.celebration_until is not None:
                    return
                self.celebration_until = time.monotonic() + settings.celebration_seconds
                pulse.trigger()
                logging.info("Scheduled noon celebration")

            def tick(self):
                now = datetime.now()  # Raspberry Pi OS local timezone
                if self.celebration_until is not None:
                    if time.monotonic() < self.celebration_until:
                        self.set_display("Happy Noon Years")
                        self.status.clear()
                        return
                    self.celebration_until = None
                if not self.synced:
                    self.set_display("Waiting for time sync…")
                    return
                if self.target is None:
                    self.target = next_target(now)
                self.target, celebrate_now = advance_target(now, self.target)
                if celebrate_now:
                    self.celebrate()
                    self.tick()
                    return
                self.set_display(format_remaining(self.target.timestamp() - now.timestamp()))
                self.status.setText("Until " + self.target.strftime("%b %d, %Y  %I:%M:%S %p") + " (local time)")

            def keyPressEvent(self, event):
                if event.isAutoRepeat():
                    return
                if event.key() == Qt.Key.Key_Escape:
                    self.close()
                elif event.key() == Qt.Key.Key_F:
                    pulse.trigger()

            def closeEvent(self, event):
                self.timer.stop()
                self.sync_timer.stop()
                self.sync_timeout.stop()
                self.process.kill()
                self.process.waitForFinished(1000)
                pulse.close()
                event.accept()

        app = QApplication(sys.argv[:1])
        window = Window()
        window.resize(1280, 720)
        window.show() if args.windowed else window.showFullScreen()
        signal.signal(signal.SIGINT, lambda *_: window.close())
        signal.signal(signal.SIGTERM, lambda *_: window.close())
        return app.exec()
    finally:
        pulse.close()


if __name__ == "__main__":
    sys.exit(main())
