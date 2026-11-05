# Raspberry Pi Noon Years Countdown

A reconstructed Python project for Raspberry Pi OS **with a desktop**. PyQt6 shows a fullscreen countdown to December 31 at **12:00 noon**, in the Pi's local timezone. The output defaults to **BCM GPIO18 (physical header pin 12)**, active high for **250 milliseconds**. It uses GPIO Zero with the lgpio backend, suitable for current Raspberry Pi boards including Pi 5.

## Install and run

1. Download the project from GitHub. Open a desktop terminal on your Pi and run:

   ```sh
   sudo apt update
   sudo apt install git
   cd ~
   git clone https://github.com/joeSparky/noon-years-countdown.git
   ```

   The remaining commands assume `~/noon-years-countdown`. You can also use GitHub's **Code → Download ZIP**, extract it, and rename the folder to `noon-years-countdown`.
2. Open a terminal on the Pi's desktop and install the OS packages:

   ```sh
   sudo apt update
   sudo apt install python3-pyqt6 python3-gpiozero python3-lgpio
   ```

3. Set the correct timezone in Raspberry Pi Configuration or `sudo raspi-config`. Enable network time synchronization:

   ```sh
   sudo timedatectl set-ntp true
   timedatectl status
   ```

4. Preview with hardware disabled:

   ```sh
   cd ~/noon-years-countdown
   python3 countdown.py --mock-gpio --skip-sync --windowed
   ```

5. Start the real fullscreen display from the desktop terminal:

   ```sh
   cd ~/noon-years-countdown
   GPIOZERO_PIN_FACTORY=lgpio python3 countdown.py
   ```

Use the system Python with these apt packages. No pip installation or virtual environment is required. Run as your normal desktop user. If GPIO permission is denied, check `groups`; add your user with `sudo usermod -aG gpio "$USER"`, then log out and back in. Stop other programs that use GPIO18.

## Keyboard controls

**F is the normal hardware test command.** T is an optional extra for rehearsing the onscreen celebration.

| Key | Action |
| --- | --- |
| F | Send one GPIO pulse; leave the countdown unchanged. |
| T | Show the configured celebration and send one GPIO pulse, as if time expired. Return to the scheduled countdown afterward. |
| Escape | Exit and return GPIO to its inactive state. |

F and T work even while waiting for time sync. **Both operate real hardware unless `--mock-gpio` is supplied.** Held keys do not repeat; pulses requested during an existing pulse are ignored. T is ignored while a celebration is already showing. A simulation does not consume the scheduled annual event; if noon occurs during a simulation, the real event follows it.

## Configuration

Edit `config.ini` while the application is stopped. Restart to apply changes. The file lives beside `countdown.py` regardless of the launch directory; use `--config /full/path/custom.ini` to select another file.

- `month`, `day`, `hour`, `minute`, `second`: annual target in local time; 24-hour clock. Defaults: December 31, 12:00:00. Choose a date that exists every year (February 29 is rejected).
- `celebration_message`: text shown at expiration. Percent signs are allowed. Keep it short enough to read on one line.
- `celebration_seconds`: how long the message stays up, default 15 seconds.
- `wait_for_sync`: default true. The display waits for `timedatectl` to report `NTPSynchronized=yes`. It retries indefinitely without freezing the keyboard or display. Fix network/NTP if it stays waiting. `sync_poll_seconds` defaults to 5.
- `pin`: BCM pin number, default 18.
- `pulse_ms`: default 250. This is software timing, approximately 250 ms, not a precision hardware timing guarantee.
- `active_high`: default true (idle low, pulse high). Set false only if your interface needs idle high and a low pulse.

The hours field expands beyond two digits when the event is more than 99 hours away. It remains an hours:minutes:seconds display; for example, `8760:00:00`. Text scales to fit the screen.

The target is selected after initial synchronization. Starting after this year's target selects next year, without a late pulse. When a running countdown crosses its target, it celebrates once and advances to next year's target. A forward clock adjustment crossing the target triggers the event; a backward adjustment cannot re-trigger an event already consumed by this process. The program does not persist event history across restarts. Sync is checked until the first successful result, then the application trusts the OS clock. Change the timezone while the application is stopped.

For an intentionally offline Pi with a verified RTC/clock, set `wait_for_sync = false` or use `--skip-sync`. Otherwise leave sync waiting enabled.

## Start automatically after desktop login

Enable desktop automatic login in `sudo raspi-config` if you want an unattended display. Then run the following **from the project folder**:

```sh
python3 install_autostart.py
```

This creates `~/.config/autostart/noon-years-countdown.desktop` using the current project's absolute path and the system Python. It runs in your graphical login session, so it supports the desktop's display environment. Keep the project in that location. Restart or log out/in to try it. If you move the project, rerun the installer. To disable startup:

```sh
rm ~/.config/autostart/noon-years-countdown.desktop
```

Use the desktop's display settings to disable screen blanking/sleep for your event. The application does not alter system power settings. It is a desktop-login application, not a boot-time system service; Raspberry Pi OS Lite requires a graphical desktop first.

## Using it again next year

No annual code or year change is needed: the target repeats every December 31 at noon. Keep this repository bookmarked for the code and instructions. Before your event, check the Pi's timezone and time synchronization, start the program, and use F to verify your hardware.

To get future updates, exit the application and run:

```sh
cd ~/noon-years-countdown
git pull --ff-only
```

If you customize settings, copy `config.ini` to `config.local.ini` and run `python3 countdown.py --config config.local.ini`. That local file is ignored by Git, so updates do not replace your settings. Keep your own backup of it. The default autostart installer uses `config.ini`; to use local settings on autostart, append `--config` and the absolute path to `config.local.ini` to the desktop entry's `Exec=` line. Review new default settings after updates. ZIP downloads can be replaced with a fresh download instead of using `git pull`; preserve your local settings first.

## GPIO connection

GPIO18 is a **3.3 V logic signal**. Connect your compatible interface's input to physical pin 12 and its ground to a Pi ground, such as physical pin 6. Use a suitable transistor, optoisolator, or relay driver for loads; do not connect a relay coil, solenoid, mains circuit, or 5 V signal directly to a GPIO. The output starts inactive and is released on ordinary exit or termination. Power loss/forced kill cannot guarantee software cleanup; use a suitable external pull-down (or pull-up for active-low interfaces) and fail-safe driver if the load requires a defined idle state.

## Troubleshooting and checks

Run from a desktop terminal to see startup errors and pulse logs. A GPIO initialization failure stops the app instead of silently pretending to operate hardware. `--mock-gpio` explicitly disables hardware and writes pulse events to the terminal.

```sh
python3 -m unittest -v
```

The included tests exercise annual selection, formatting, configuration validation, pulse overlap, timing and shutdown with a mocked output. On the actual Pi, run the preview first, then check F with a suitable indicator/meter or oscilloscope, and T with your intended load disconnected. For a short end-to-end scheduling test, temporarily set the target to a minute or two in the future today, restart, and verify a single celebration/pulse followed by next year's countdown. Restore December 31 noon afterward.

The project was checked off-device; actual Raspberry Pi GPIO operation and desktop autostart must be verified on your Pi.

## Reference documentation

- GPIO Zero installation: https://gpiozero.readthedocs.io/en/stable/installing.html
- Raspberry Pi GPIO guidance: https://www.raspberrypi.com/documentation/computers/os.html#use-gpio-from-python
- Time synchronization commands: https://www.freedesktop.org/software/systemd/man/latest/timedatectl.html
