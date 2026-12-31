@echo off
setlocal
cd /d "%~dp0"
rem Add the default MSYS2 UCRT64 compiler/runtime location when present.
if exist "C:\msys64\ucrt64\bin\g++.exe" set "PATH=C:\msys64\ucrt64\bin;%PATH%"
where g++ >nul 2>nul
if errorlevel 1 (
echo ERROR: g++ was not found.
echo Install it in MSYS2 UCRT64 with:
echo pacman -S --needed mingw-w64-ucrt-x86_64-gcc
echo Or add your MSYS2 ucrt64\bin folder to the Windows PATH.
pause
exit /b 1
)
python --version >nul 2>nul
if errorlevel 1 (
py -3 cram_generator.py
) else (
python cram_generator.py
)
if errorlevel 1 pause
endlocal
