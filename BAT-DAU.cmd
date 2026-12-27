@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -B setup_vi.py
) else (
  python -B setup_vi.py
)
if errorlevel 1 echo Xem BAT-DAU.md neu co loi. Can Python 3.10 tro len.
pause
