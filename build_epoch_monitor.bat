@echo off
echo Building Epoch Monitor executable...
echo.

REM Install PyInstaller if not already installed
pip install pyinstaller

REM Build the executable
pyinstaller --onefile --noconsole --name "EpochMonitor" epoch_monitor.py

echo.
echo Build complete! Executable is in the 'dist' folder.
echo.
pause