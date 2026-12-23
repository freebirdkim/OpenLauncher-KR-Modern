@echo off
rem OpenLauncher KR launcher (skips Microsoft Store Python stub)
setlocal
set "SCRIPT=%~dp0openlauncher.py"

rem 1) Try Python Launcher for Windows (pyw / py)
where pyw >NUL 2>&1 && (start "" pyw -3 "%SCRIPT%" & exit /B 0)
where py >NUL 2>&1 && (start "" py -3 "%SCRIPT%" & exit /B 0)

rem 2) Try standard per-user / system Python installs
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*") do (
    if exist "%%D\pythonw.exe" (start "" "%%D\pythonw.exe" "%SCRIPT%" & exit /B 0)
    if exist "%%D\python.exe" (start "" "%%D\python.exe" "%SCRIPT%" & exit /B 0)
)
for /d %%D in ("C:\Python*") do (
    if exist "%%D\pythonw.exe" (start "" "%%D\pythonw.exe" "%SCRIPT%" & exit /B 0)
)

rem 3) Fallback: PATH pythonw/python only if NOT Microsoft Store stub
for /f "delims=" %%P in ('where pythonw 2^>NUL') do (
    echo %%P | find /i "WindowsApps" >NUL || (start "" "%%P" "%SCRIPT%" & exit /B 0)
)
for /f "delims=" %%P in ('where python 2^>NUL') do (
    echo %%P | find /i "WindowsApps" >NUL || (start "" "%%P" "%SCRIPT%" & exit /B 0)
)

echo Python 3.10+ not found in PATH or standard folders.
echo Install from https://www.python.org/downloads/ (tick "Add python.exe to PATH").
pause
