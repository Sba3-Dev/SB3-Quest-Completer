@echo off
setlocal

echo ============================================
echo  SB3 Quest Completer - Build
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH.
    pause
    exit /b 1
)

echo [1/5] Installing dependencies...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

echo [2/5] Cleaning old builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist SB3Updater.exe del /q SB3Updater.exe

echo [3/5] Building SB3Updater.exe...
python -m PyInstaller --noconfirm --onefile --windowed --name SB3Updater updater.py
if errorlevel 1 (
    echo [ERROR] Updater build failed.
    pause
    exit /b 1
)
if exist dist\SB3Updater.exe (
    copy /y dist\SB3Updater.exe .\SB3Updater.exe >nul
    echo       SB3Updater.exe copied.
)

echo [4/5] Building main app...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
python -m PyInstaller --noconfirm SB3QuestCompleter.spec
if errorlevel 1 (
    echo [ERROR] App build failed.
    pause
    exit /b 1
)

echo [5/5] Building installer...
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
)

echo.
echo ============================================
echo  Build complete!
echo  Portable: dist\SB3QuestCompleter\
echo  Installer: dist\SB3QuestCompleterSetup.exe (if Inno installed)
echo ============================================
pause