import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

import pyperclip

from clip_epoch import EpochMonitor


class EpochMonitorTests(unittest.TestCase):
    def setUp(self):
        self.monitor = EpochMonitor()

    def test_epoch_seconds_and_milliseconds(self):
        seconds = self.monitor.convert_epoch_to_formats("1700000000")
        milliseconds = self.monitor.convert_epoch_to_formats("1700000000123")
        self.assertEqual(seconds["ISO 8601 + Z"], "2023-11-14T22:13:20Z")
        self.assertEqual(seconds["Epoch (ms)"], "1700000000000")
        self.assertEqual(milliseconds["Epoch (ms)"], "1700000000123")
        self.assertTrue(milliseconds["Date Time (ms)"].endswith(".123"))
        for value in ("1700000000", "1700000000123"):
            self.assertTrue(self.monitor.is_epoch_timestamp(value))
        for value in ("123", "17000000000000", "not a timestamp"):
            self.assertFalse(self.monitor.is_epoch_timestamp(value))

    def test_z_input_is_utc(self):
        parsed = self.monitor.parse_datetime_string("2023-11-14T22:13:20Z")
        self.assertEqual(parsed, datetime(2023, 11, 14, 22, 13, 20, tzinfo=timezone.utc))
        formats = self.monitor.convert_datetime_to_formats(parsed)
        self.assertEqual(formats["Epoch (sec)"], "1700000000")
        self.assertEqual(formats["ISO 8601 + Z"], "2023-11-14T22:13:20Z")

    def test_local_and_ambiguous_date_inputs(self):
        parsed = self.monitor.parse_datetime_string("01/02/2026 10:30")
        self.assertEqual(parsed, datetime(2026, 2, 1, 10, 30))
        self.assertEqual(
            self.monitor.convert_datetime_to_formats(parsed)["Epoch (sec)"],
            str(int(parsed.timestamp())),
        )
        self.assertIsNone(self.monitor.parse_datetime_string("not a date"))

    def test_changing_to_unrecognized_text_clears_menu(self):
        icon = Mock()
        with patch("epoch_monitor.pyperclip.paste", side_effect=["1700000000", "hello", "hello"]):
            self.monitor.manual_check(icon)
            self.assertTrue(self.monitor.converted_formats)
            self.assertTrue(any("1700000000" in entry.text for entry in icon.menu.items))
            self.monitor.manual_check(icon)
            self.assertEqual(self.monitor.converted_formats, {})
            self.assertTrue(any(entry.text == "No timestamp detected" for entry in icon.menu.items))
            cleared_menu = icon.menu
            self.monitor.manual_check(icon)
        self.assertIs(icon.menu, cleared_menu)

    def test_clipboard_read_failure_is_reported(self):
        with patch("epoch_monitor.pyperclip.paste", side_effect=pyperclip.PyperclipException("failed")):
            with self.assertLogs("epoch_monitor", level="ERROR"):
                self.assertFalse(self.monitor.check_clipboard())

    def test_current_epoch_is_calculated_when_selected(self):
        menu = self.monitor.create_menu(Mock())
        current_item = next(entry for entry in menu.items if entry.text == "Copy current epoch (ms)")
        with patch("epoch_monitor.time.time_ns", return_value=1700000000123000000):
            with patch.object(self.monitor, "copy_to_clipboard") as copy:
                current_item(Mock())
        copy.assert_called_once_with("1700000000123")


if __name__ == "__main__":
    unittest.main()
