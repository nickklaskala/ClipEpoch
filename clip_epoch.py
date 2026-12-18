import ctypes
import time
import pyperclip
import pystray
from PIL import Image, ImageDraw
from pystray import MenuItem as item
from datetime import datetime
import threading
import winreg


class _LeftClickMenu(pystray.Menu):
    """Shows the context menu on left-click as well as right-click."""
    def __call__(self, icon):
        # Re-invoke the notify handler as a right-click (0x0205 = WM_RBUTTONUP)
        icon._on_notify(0, 0x0205)


class _TrayIcon(pystray.Icon):
    def __init__(self, monitor, *args, **kwargs):
        self.monitor = monitor
        super().__init__(*args, **kwargs)

    def _on_notify(self, wparam, lparam):
        if lparam == 0x0205:  # WM_RBUTTONUP
            self.menu = self.monitor.create_menu(self)
        super()._on_notify(wparam, lparam)


class ClipEpoch:
    def __init__(self):
        self.last_clipboard = ""
        self.converted_formats = {}
        self.is_valid_epoch = False
        
    def is_dark_theme(self):
        """Check whether Windows is using its dark system theme."""
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            try:
                light_theme, _ = winreg.QueryValueEx(key, "SystemUsesLightTheme")
            except FileNotFoundError:
                light_theme, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return light_theme == 0

    def enable_windows_dark_menus(self):
        """Allow native Windows menus to follow the system light/dark theme."""
        try:
            uxtheme = ctypes.WinDLL("uxtheme")
            set_preferred_app_mode = uxtheme[135]
            set_preferred_app_mode.argtypes = [ctypes.c_int]
            set_preferred_app_mode.restype = ctypes.c_int
            flush_menu_themes = uxtheme[136]
            flush_menu_themes.argtypes = []
            flush_menu_themes.restype = None
            set_preferred_app_mode(1)
            flush_menu_themes()
        except (AttributeError, OSError) as error:
            print(f"Could not enable Windows dark menu theme: {error}")

    def create_icon(self, dark_theme):
        """Create a clock icon with contrast suited to the Windows theme."""
        width = 64
        height = 64
        image = Image.new("RGBA", (width, height), color=(0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        foreground = "#FFFFFF" if dark_theme else "#1F1F1F"
        draw.ellipse([12, 12, 52, 52], outline=foreground, width=3)
        draw.line([32, 32, 32, 20], fill=foreground, width=3)
        draw.line([32, 32, 42, 32], fill=foreground, width=3)
        return image
    
    def is_epoch_timestamp(self, text):
        """Check if text is a valid epoch timestamp (10 or 13 digits)"""
        text = text.strip()
        # Check if it's all digits
        if not text.isdigit():
            return False
        # Check if it's 10 digits (seconds) or 13 digits (milliseconds)
        if len(text) == 10 or len(text) == 13:
            try:
                # Try to convert to datetime to verify it's valid
                if len(text) == 10:
                    dt = datetime.fromtimestamp(int(text))
                else:
                    dt = datetime.fromtimestamp(int(text) / 1000)
                # Check if year is reasonable (between 1970 and 2100)
                if 1970 <= dt.year <= 2100:
                    return True
            except:
                pass
        return False
    
    def parse_datetime_string(self, text):
        """Try to parse text as a datetime string in various formats"""
        text = text.strip()
        
        # Common datetime formats to try
        formats = [
            "%Y-%m-%dT%H:%M:%S",       # ISO 8601 without timezone
            "%Y-%m-%dT%H:%M:%SZ",      # ISO 8601 with Z
            "%Y-%m-%d %H:%M:%S",       # Common datetime
            "%Y-%m-%d",                # Date only
            "%d/%m/%Y %H:%M:%S",       # European format with seconds
            "%d/%m/%Y %H:%M",          # European format
            "%m/%d/%Y %I:%M:%S %p",    # US format with AM/PM and seconds
            "%m/%d/%Y %I:%M %p",       # US format with AM/PM
            "%m/%d/%Y %H:%M:%S",       # US format 24hr with seconds
            "%m/%d/%Y %H:%M",          # US format 24hr
            "%B %d, %Y %I:%M:%S %p",   # "January 14, 2026 10:30:45 PM"
            "%B %d, %Y",               # "January 14, 2026"
            "%b %d, %Y %H:%M",         # "Jan 14, 2026 10:30"
            "%b %d, %Y",               # "Jan 14, 2026"
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(text, fmt)
                return dt
            except ValueError:
                continue
        
        return None
    
    def convert_epoch_to_formats(self, epoch_str):
        """Convert epoch timestamp to multiple datetime formats"""
        epoch_str = epoch_str.strip()
        formats = {}
        
        try:
            # Determine if seconds or milliseconds
            if len(epoch_str) == 10:
                timestamp = int(epoch_str)
                dt = datetime.fromtimestamp(timestamp)
            else:  # 13 digits
                timestamp = int(epoch_str) / 1000
                dt = datetime.fromtimestamp(timestamp)
            
            # Generate various formats
            ms = int(epoch_str) % 1000 if len(epoch_str) == 13 else 0
            tz_str = datetime.fromtimestamp(timestamp).astimezone().strftime("%z")
            formats['ISO 8601'] = dt.strftime("%Y-%m-%dT%H:%M:%S")
            formats['ISO 8601 + Z'] = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            formats['Date Time'] = dt.strftime("%Y-%m-%d %H:%M:%S")
            formats['Date Time (ms)'] = f"{dt.strftime('%Y-%m-%d %H:%M:%S')}.{ms:03d}"
            formats['Date Time (ms+tz)'] = f"{dt.strftime('%Y-%m-%d %H:%M:%S')}.{ms:03d} {tz_str}"
            formats['US Format'] = dt.strftime("%m/%d/%Y %I:%M:%S %p")
            formats['European'] = dt.strftime("%d/%m/%Y %H:%M:%S")
            formats['Long Format'] = dt.strftime("%B %d, %Y %I:%M:%S %p")
            formats['Short Format'] = dt.strftime("%b %d, %Y %H:%M")
            formats['Date Only'] = dt.strftime("%Y-%m-%d")
            formats['Time Only'] = dt.strftime("%H:%M:%S")
            formats['Epoch (sec)'] = str(int(timestamp)) if len(epoch_str) == 13 else epoch_str
            formats['Epoch (ms)'] = str(int(timestamp * 1000)) if len(epoch_str) == 10 else epoch_str
            
            return formats
        except Exception as e:
            print(f"Error converting epoch: {e}")
            return {}
    
    def convert_datetime_to_formats(self, dt):
        """Convert datetime object to multiple formats including epoch"""
        formats = {}
        
        try:
            timestamp = int(dt.timestamp())
            ms = dt.microsecond // 1000
            tz_str = dt.astimezone().strftime("%z")
            
            # Generate various formats
            formats['ISO 8601'] = dt.strftime("%Y-%m-%dT%H:%M:%S")
            formats['ISO 8601 + Z'] = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            formats['Date Time'] = dt.strftime("%Y-%m-%d %H:%M:%S")
            formats['Date Time (ms)'] = f"{dt.strftime('%Y-%m-%d %H:%M:%S')}.{ms:03d}"
            formats['Date Time (ms+tz)'] = f"{dt.strftime('%Y-%m-%d %H:%M:%S')}.{ms:03d} {tz_str}"
            formats['US Format'] = dt.strftime("%m/%d/%Y %I:%M:%S %p")
            formats['European'] = dt.strftime("%d/%m/%Y %H:%M:%S")
            formats['Long Format'] = dt.strftime("%B %d, %Y %I:%M:%S %p")
            formats['Short Format'] = dt.strftime("%b %d, %Y %H:%M")
            formats['Date Only'] = dt.strftime("%Y-%m-%d")
            formats['Time Only'] = dt.strftime("%H:%M:%S")
            formats['Epoch (sec)'] = str(timestamp)
            formats['Epoch (ms)'] = str(timestamp * 1000)
            
            return formats
        except Exception as e:
            print(f"Error converting datetime: {e}")
            return {}
    
    def copy_to_clipboard(self, text):
        """Copy text to clipboard"""
        pyperclip.copy(text)
        print(f"Copied to clipboard: {text}")
    
    def check_clipboard(self):
        """Check clipboard for epoch timestamps or datetime strings"""
        try:
            current = pyperclip.paste()
            
            # Only process if clipboard changed
            if current != self.last_clipboard:
                self.last_clipboard = current
                
                # Check if it's an epoch timestamp
                if self.is_epoch_timestamp(current):
                    print(f"Detected epoch timestamp: {current}")
                    self.converted_formats = self.convert_epoch_to_formats(current)
                    self.is_valid_epoch = True
                    return True
                
                # Check if it's a datetime string
                dt = self.parse_datetime_string(current)
                if dt:
                    print(f"Detected datetime string: {current}")
                    self.converted_formats = self.convert_datetime_to_formats(dt)
                    self.is_valid_epoch = True
                    return True
                
                # Not a valid timestamp
                self.is_valid_epoch = False
                self.converted_formats = {}
        except Exception as e:
            print(f"Error checking clipboard: {e}")
        
        return False
    
    def create_menu(self, icon):
        """Create the system tray menu"""
        menu_items = []

        def make_copy_handler(v):
            return lambda: self.copy_to_clipboard(v)

        if self.is_valid_epoch and self.converted_formats:
            menu_items.append(item(f"Source: {self.last_clipboard[:30]}", lambda: None, enabled=False))
            menu_items.append(pystray.Menu.SEPARATOR)

            max_len = max(len(k) for k in self.converted_formats)
            for format_name, value in self.converted_formats.items():
                menu_items.append(
                    item(f"{value}\t{format_name}", make_copy_handler(value))
                )
        else:
            menu_items.append(item("No timestamp detected", lambda: None, enabled=False))
            menu_items.append(item("Copy any epoch or datetime...", lambda: None, enabled=False))

        now_ms = str(int(datetime.now().timestamp() * 1000))
        menu_items.append(pystray.Menu.SEPARATOR)
        menu_items.append(item(f"{now_ms}\tNow (ms)", make_copy_handler(now_ms)))
        menu_items.append(pystray.Menu.SEPARATOR)

        menu_items.append(item("Check Clipboard Now", lambda: self.manual_check(icon)))
        menu_items.append(item("Exit", lambda: icon.stop()))

        return _LeftClickMenu(*menu_items)

    def manual_check(self, icon):
        """Manually check clipboard and refresh menu"""
        if self.check_clipboard():
            icon.menu = self.create_menu(icon)
            icon.update_menu()
        print("Manual clipboard check completed")

    def monitor_clipboard(self, icon):
        """Background thread to monitor clipboard"""
        while True:
            try:
                dark_theme = self.is_dark_theme()
                if dark_theme != self.dark_theme:
                    self.enable_windows_dark_menus()
                    icon.icon = self.create_icon(dark_theme)
                    self.dark_theme = dark_theme
                    icon.update_menu()

                changed = self.check_clipboard()
                if changed:
                    icon.menu = self.create_menu(icon)
                    icon.update_menu()
                time.sleep(0.5)
            except Exception as error:
                print(f"Error monitoring clipboard or Windows theme: {error}")
                break

    def run(self):
        """Start the system tray application"""
        print("ClipEpoch started. Monitoring clipboard for timestamps...")
        self.enable_windows_dark_menus()
        self.dark_theme = self.is_dark_theme()

        icon = _TrayIcon(
            self,
            "clip_epoch",
            self.create_icon(self.dark_theme),
            "ClipEpoch",
            menu=self.create_menu(None)
        )

        monitor_thread = threading.Thread(target=self.monitor_clipboard, args=(icon,), daemon=True)
        monitor_thread.start()

        icon.run()


if __name__ == "__main__":
    monitor = ClipEpoch()
    monitor.run()
