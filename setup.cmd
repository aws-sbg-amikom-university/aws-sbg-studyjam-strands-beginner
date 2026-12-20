@echo off
rem Windows entry point. In a terminal in this folder, type: .\setup.cmd
rem It exists because Windows blocks downloaded .ps1 files by default.
cd /d "%~dp0"
if not exist "%~dp0scripts\setup.ps1" (
  echo.
  echo File project tidak lengkap. Kalau ini dibuka langsung dari dalam ZIP:
  echo   1. Tutup jendela ini.
  echo   2. Klik kanan file ZIP, pilih "Extract All...".
  echo   3. Jalankan setup.cmd dari folder hasil ekstrak.
  pause
  exit /b 1
)
rem PowerShell 7 leaves settings behind that break Windows PowerShell.
set "PSModulePath="
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup.ps1"
set "SETUP_EXIT=%ERRORLEVEL%"
pause
exit /b %SETUP_EXIT%
