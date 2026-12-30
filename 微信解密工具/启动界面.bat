@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal
set "PY="
if defined WXDB_PYTHON set "PY=%WXDB_PYTHON%"
if not defined PY if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" set "PY=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
if not defined PY (
  for /f "delims=" %%P in ('where python 2^>nul') do if not defined PY set "PY=%%P"
)
if not defined PY (
  echo.
  echo [FAIL] No Python found. Install Python 3.9+ or set WXDB_PYTHON.
  echo.
  pause
  exit /b 1
)
echo Using: %PY%
echo.
"%PY%" "wx_decrypt.py" --gui
if errorlevel 1 (
  echo.
  echo GUI failed. Try: "%PY%" "wx_decrypt.py" --cli"
  pause
)
endlocal