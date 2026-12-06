@echo off

pyinstaller --noconfirm --clean --onefile --windowed --icon=icon.ico --version-file=version.txt --name=MittProgram main.py

if errorlevel 1 exit /b 1

"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss

if errorlevel 1 exit /b 1

pause