import unittest
from unittest.mock import patch

import pystray

from clip_epoch import ClipEpoch, _TrayIcon


class TrayNowTests(unittest.TestCase):
    def test_now_is_refreshed_for_left_and_right_clicks(self):
        monitor = ClipEpoch()
        icon = _TrayIcon(monitor, "test_clip_epoch")

        with patch.object(icon, "update_menu"), \
                patch.object(pystray.Icon, "_on_notify") as show_menu, \
                patch("clip_epoch.datetime") as clock, \
                patch.object(monitor, "copy_to_clipboard") as copy:
            clock.now.return_value.timestamp.return_value = 1700000000.123
            icon._on_notify(0, 0x0205)
            first = next(entry for entry in icon.menu.items if "Now (ms)" in entry.text)
            self.assertEqual(first.text, "1700000000123\tNow (ms)")
            first(icon)
            copy.assert_called_with("1700000000123")

            clock.now.return_value.timestamp.return_value = 1700000001.456
            icon.menu(icon)
            second = next(entry for entry in icon.menu.items if "Now (ms)" in entry.text)
            self.assertEqual(second.text, "1700000001456\tNow (ms)")
            second(icon)
            copy.assert_called_with("1700000001456")
            self.assertEqual(show_menu.call_count, 2)


if __name__ == "__main__":
    unittest.main()
