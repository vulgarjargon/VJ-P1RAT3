@echo off
setlocal
title VJ-P1RAT3
cd /d "%~dp0"
cls

echo.
echo  VJ-P1RAT3
echo  Checking Python installation...
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 --version >nul 2>nul
    if %errorlevel%==0 (
        cls
        py -3 "%~dp0VJ-P1RAT3.py"
        goto :end
    )
)

where python >nul 2>nul
if %errorlevel%==0 (
    python --version >nul 2>nul
    if %errorlevel%==0 (
        cls
        python "%~dp0VJ-P1RAT3.py"
        goto :end
    )
)

cls
echo.
echo  VJ-P1RAT3
echo.
echo  Python 3 was not found.
echo.
echo  Install Python 3 from:
echo  https://www.python.org/downloads/
echo.
echo  During installation, enable:
echo  Add Python to PATH
echo.
pause

:end
endlocal
