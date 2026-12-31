@echo off
cd /d "%~dp0"
set "PATH=C:\msys64\ucrt64\bin;%PATH%"
g++ -O3 -DNDEBUG -std=c++17 -shared -static cram_core.cpp -o cram_core_v5.dll || goto :fail
python -m pip install pyinstaller || goto :fail
python -m PyInstaller --noconfirm --noconsole --onedir --name "CRAM Generator" --add-binary "cram_core_v5.dll;." cram_generator.py || goto :fail
echo Done: dist\CRAM Generator
pause
exit /b 0
:fail
echo Build failed.
pause
exit /b 1