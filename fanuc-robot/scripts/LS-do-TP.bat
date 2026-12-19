@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not exist "%~dp0Kompiluj-LS.exe" (
    echo Brak Kompiluj-LS.exe w tym samym folderze.
    pause
    exit /b 1
)
start "" "%~dp0Kompiluj-LS.exe" %*
