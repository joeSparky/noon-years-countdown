#!/usr/bin/env python3
"""Install an XDG desktop-session autostart entry for this project."""
from pathlib import Path
import sys


def desktop_quote(value):
    # Desktop-entry Exec quoting, not shell quoting. Percent introduces field codes.
    value = str(value).replace("%", "%%")
    for char in ("\\", '"', "`", "$"):
        value = value.replace(char, "\\" + char)
    # Desktop-entry string escaping happens before Exec parsing.
    return '"' + value.replace("\\", "\\\\") + '"'


def main():
    if sys.platform != "linux":
        raise SystemExit("Run this installer on your Raspberry Pi desktop.")
    script = Path(__file__).resolve().with_name("countdown.py")
    folder = Path.home() / ".config" / "autostart"
    folder.mkdir(parents=True, exist_ok=True)
    entry = folder / "noon-years-countdown.desktop"
    entry.write_text(
        "[Desktop Entry]\nType=Application\nName=Noon Years Countdown\n"
        "Comment=Fullscreen annual noon countdown\n"
        "Exec=/usr/bin/env GPIOZERO_PIN_FACTORY=lgpio /usr/bin/python3 "
        + desktop_quote(script) + "\nTerminal=false\n", encoding="utf-8")
    print(f"Installed {entry}\nStarts after your next desktop login.")


if __name__ == "__main__":
    main()
