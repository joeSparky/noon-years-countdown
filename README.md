# Raspberry Pi Noon Years Countdown

A reconstructed Python project for Raspberry Pi OS **with a desktop**. PyQt6 shows a fullscreen countdown to **12:00 noon every day**, in the Pi's local timezone. The output defaults to **BCM GPIO18 (physical header pin 12)**, active high for **250 milliseconds**. It uses GPIO Zero with the lgpio backend, suitable for current Raspberry Pi boards including Pi 5.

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
   sudo apt install python3-pyqt6 python3-gpiozero python3-lgpio fonts-dejavu-core
   ```

3. Set the correct timezone in Raspberry Pi Configuration or `sudo raspi-config`. Enable network time synchronization:

   ```sh
   sudo timedatectl set-ntp true
   timedatectl status
   ```

4. Start the real fullscreen display from the desktop terminal:

   ```sh
   cd ~/noon-years-countdown
   GPIOZERO_PIN_FACTORY=lgpio python3 countdown.py
   ```

Use the system Python with these apt packages. No pip installation or virtual environment is required. Run as your normal desktop user. If GPIO permission is denied, check `groups`; add your user with `sudo usermod -aG gpio "$USER"`, then log out and back in. Stop other programs that use GPIO18.

## Keyboard controls

| Key | Action |
| --- | --- |
| F | Send one GPIO pulse without changing the countdown. |
| Escape | Exit and return GPIO to its inactive state. |

F is available while the display waits for time synchronization. Held keys do not repeat. Pulse requests during an active pulse are ignored.

## Configuration

Edit `config.ini` while the application is stopped. Restart to apply changes. The file lives beside `countdown.py` regardless of the launch directory; use `--config /full/path/custom.ini` to select another file.

- `celebration_seconds`: how long the timer holds at `00:00:00` at noon, default 15 seconds.
- `sync_poll_seconds`: how often to check for network time synchronization, default 5 seconds. The countdown waits until `timedatectl` reports `NTPSynchronized=yes`.
- `pin`: BCM pin number, default 18.
- `pulse_ms`: default 250. This is software timing, approximately 250 ms, not a precision hardware timing guarantee.
- `active_high`: default true (idle low, pulse high). Set false only if your interface needs idle high and a low pulse.

The display shows the time synchronization status until the clock synchronizes. Once synchronized, it shows only the countdown. At local noon it sends a GPIO pulse, briefly holds at `00:00:00`, and then counts down to the next noon. If the Pi starts or synchronizes after noon, it counts down to tomorrow. A running countdown fires only during the scheduled noon second. A clock rollback does not repeat a noon already consumed by the running process. Event history is kept in memory.

## Backup Wi-Fi for time synchronization

On each Pi, save two distinct Wi-Fi profiles in NetworkManager: museum Wi-Fi and a staff iPhone hotspot. Connect to each once from the Pi desktop to save its credentials. Either phone can provide the backup using the same SSID and password; turn on one at a time. Give the museum profile higher autoconnect priority for a predictable first connection.

The screen shows the connected SSID while waiting for time sync. After 60 seconds on that connection without sync, it also shows the alternate SSID it is looking for. It stays on the current network while the alternate is absent and requests a switch when it appears. After sync, the screen shows only the timer and stops initiating Wi-Fi switches.

With a different number of saved Wi-Fi profiles or without NetworkManager, the app still waits for time sync and leaves network selection to the OS.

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

## Updates

To get future updates, exit the application and run:

```sh
cd ~/noon-years-countdown
git pull --ff-only
```

If you customize settings, copy `config.ini` to `config.local.ini` and run `python3 countdown.py --config config.local.ini`. That local file is ignored by Git, so updates do not replace your settings. Keep your own backup of it. The default autostart installer uses `config.ini`; to use local settings on autostart, append `--config` and the absolute path to `config.local.ini` to the desktop entry's `Exec=` line. Review new default settings after updates. ZIP downloads can be replaced with a fresh download instead of using `git pull`; preserve your local settings first.

## GPIO connection

GPIO18 is a **3.3 V logic signal**. Connect your compatible interface's input to physical pin 12 and its ground to a Pi ground, such as physical pin 6. Use a suitable transistor, optoisolator, or relay driver for loads; do not connect a relay coil, solenoid, mains circuit, or 5 V signal directly to a GPIO. The output starts inactive and is released on ordinary exit or termination. Power loss/forced kill cannot guarantee software cleanup; use a suitable external pull-down (or pull-up for active-low interfaces) and fail-safe driver if the load requires a defined idle state.

## Troubleshooting and checks

Run from a desktop terminal to see startup errors and pulse logs. A GPIO initialization failure stops the app.

```sh
python3 -m unittest -v
```

The tests cover daily scheduling, countdown formatting, and pulse timing and shutdown with a mocked output.

The project was checked off-device; actual Raspberry Pi GPIO operation and desktop autostart must be verified on your Pi.

## Reference documentation

- GPIO Zero installation: https://gpiozero.readthedocs.io/en/stable/installing.html
- Raspberry Pi GPIO guidance: https://www.raspberrypi.com/documentation/computers/os.html#use-gpio-from-python
- Time synchronization commands: https://www.freedesktop.org/software/systemd/man/latest/timedatectl.html
