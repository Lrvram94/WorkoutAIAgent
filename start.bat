@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 goto directory_error

where py >nul 2>nul
if errorlevel 1 goto check_python
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 goto run_py

:check_python
where python >nul 2>nul
if errorlevel 1 goto missing_python
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if errorlevel 1 goto missing_python
python -u launcher.py
set "APP_EXIT=%ERRORLEVEL%"
goto finish

:run_py
py -3 -u launcher.py
set "APP_EXIT=%ERRORLEVEL%"
goto finish

:missing_python
echo Python 3.10 or newer was not found. Install Python from https://www.python.org/downloads/
echo During installation, enable the Python launcher or add Python to PATH.
set "APP_EXIT=1"
goto finish

:directory_error
echo Could not open the project folder. Extract the downloaded ZIP before starting the app.
set "APP_EXIT=1"

:finish
echo.
echo Press any key to close this window.
pause >nul
exit /b %APP_EXIT%
