"""Monitor the Windows clipboard for Unix timestamps and dates."""

import logging
import threading
import time
from datetime import datetime, timezone

import pyperclip
import pystray
from PIL import Image, ImageDraw
from pystray import MenuItem as item


logger = logging.getLogger(__name__)


class _LeftClickMenu(pystray.Menu):
    """Show the Windows tray context menu on left-click as well."""

    def __call__(self, icon):
        icon._on_notify(0, 0x0205)  # WM_RBUTTONUP


class EpochMonitor:
    def __init__(self):
        self.last_clipboard = None
        self.converted_formats = {}

    def create_icon(self):
        image = Image.new("RGB", (64, 64), color="#2c3e50")
        draw = ImageDraw.Draw(image)
        draw.ellipse([12, 12, 52, 52], fill="#3498db", outline="white", width=2)
        draw.line([32, 32, 32, 20], fill="white", width=3)
        draw.line([32, 32, 42, 32], fill="white", width=2)
        return image

    def is_epoch_timestamp(self, text):
        text = text.strip()
        if not text.isascii() or not text.isdigit() or len(text) not in (10, 13):
            return False
        try:
            timestamp = int(text) / 1000 if len(text) == 13 else int(text)
            return 1970 <= datetime.fromtimestamp(timestamp).year <= 2100
        except (OverflowError, OSError, ValueError):
            return False

    def parse_datetime_string(self, text):
        text = text.strip()
        formats = [
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%m/%d/%Y %I:%M:%S %p",
            "%m/%d/%Y %I:%M %p",
            "%m/%d/%Y %H:%M:%S",
            "%m/%d/%Y %H:%M",
            "%B %d, %Y %I:%M:%S %p",
            "%B %d, %Y",
            "%b %d, %Y %H:%M",
            "%b %d, %Y",
        ]
        for fmt in formats:
            try:
                dt = datetime.strptime(text, fmt)
            except ValueError:
                continue
            return dt.replace(tzinfo=timezone.utc) if fmt.endswith("Z") else dt
        return None

    def convert_epoch_to_formats(self, epoch_str):
        epoch_str = epoch_str.strip()
        timestamp = int(epoch_str) / 1000 if len(epoch_str) == 13 else int(epoch_str)
        return self.convert_datetime_to_formats(datetime.fromtimestamp(timestamp))

    def convert_datetime_to_formats(self, dt):
        timestamp = dt.timestamp()
        local = dt.astimezone()
        utc = dt.astimezone(timezone.utc)
        return {
            "ISO 8601": local.strftime("%Y-%m-%dT%H:%M:%S"),
            "ISO 8601 + Z": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "Date Time": local.strftime("%Y-%m-%d %H:%M:%S"),
            "Date Time (ms)": local.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
            "Date Time (ms+tz)": local.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            + local.strftime(" %z"),
            "US Format": local.strftime("%m/%d/%Y %I:%M:%S %p"),
            "European": local.strftime("%d/%m/%Y %H:%M:%S"),
            "Long Format": local.strftime("%B %d, %Y %I:%M:%S %p"),
            "Short Format": local.strftime("%b %d, %Y %H:%M"),
            "Date Only": local.strftime("%Y-%m-%d"),
            "Time Only": local.strftime("%H:%M:%S"),
            "Epoch (sec)": str(int(timestamp)),
            "Epoch (ms)": str(int(round(timestamp * 1000))),
        }

    def copy_to_clipboard(self, text):
        try:
            pyperclip.copy(text)
        except pyperclip.PyperclipException:
            logger.exception("Could not copy to the clipboard")

    def check_clipboard(self):
        try:
            current = pyperclip.paste()
        except pyperclip.PyperclipException:
            logger.exception("Could not read the clipboard")
            return False

        if current == self.last_clipboard:
            return False
        self.last_clipboard = current
        try:
            if self.is_epoch_timestamp(current):
                self.converted_formats = self.convert_epoch_to_formats(current)
            else:
                dt = self.parse_datetime_string(current)
                self.converted_formats = self.convert_datetime_to_formats(dt) if dt else {}
        except (OverflowError, OSError, ValueError):
            logger.exception("Could not convert clipboard timestamp")
            self.converted_formats = {}
        return True

    def create_menu(self, icon):
        menu_items = []

        def make_copy_handler(value):
            return lambda: self.copy_to_clipboard(value)

        if self.converted_formats:
            menu_items.append(item(f"Source: {self.last_clipboard[:30]}", lambda: None, enabled=False))
            menu_items.append(pystray.Menu.SEPARATOR)
            for name, value in self.converted_formats.items():
                menu_items.append(item(f"{value}\t{name}", make_copy_handler(value)))
        else:
            menu_items.append(item("No timestamp detected", lambda: None, enabled=False))
            menu_items.append(item("Copy any epoch or datetime...", lambda: None, enabled=False))

        menu_items.append(pystray.Menu.SEPARATOR)
        menu_items.append(item(
            "Copy current epoch (ms)",
            lambda: self.copy_to_clipboard(str(time.time_ns() // 1_000_000)),
        ))
        menu_items.append(pystray.Menu.SEPARATOR)
        menu_items.append(item("Check Clipboard Now", lambda: self.manual_check(icon)))
        menu_items.append(item("Exit", lambda: icon.stop()))
        return _LeftClickMenu(*menu_items)

    def manual_check(self, icon):
        if self.check_clipboard():
            icon.menu = self.create_menu(icon)

    def monitor_clipboard(self, icon):
        while True:
            self.manual_check(icon)
            time.sleep(0.5)

    def run(self):
        icon = pystray.Icon(
            "epoch_monitor",
            self.create_icon(),
            "Epoch Monitor",
            menu=self.create_menu(None),
        )
        monitor_thread = threading.Thread(target=self.monitor_clipboard, args=(icon,), daemon=True)
        monitor_thread.start()
        logger.info("Epoch Monitor started")
        icon.run()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    EpochMonitor().run()
