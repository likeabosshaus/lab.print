@echo off
setlocal
title LAB.PRINT installer
set "SRC=%~dp0com.lab.print"
if not exist "%SRC%\CSXS\manifest.xml" set "SRC=%~dp0..\com.lab.print"
if not exist "%SRC%\CSXS\manifest.xml" (
  echo [X] Cannot find the "com.lab.print" folder next to this installer.
  echo     Unzip the whole package first, then run this file again.
  pause
  exit /b 1
)
set "DEST=%APPDATA%\Adobe\CEP\extensions\com.lab.print"
echo Installing LAB.PRINT to:
echo   %DEST%
if exist "%DEST%" rmdir /s /q "%DEST%"
mkdir "%DEST%" 2>nul
xcopy "%SRC%" "%DEST%" /e /i /y /q >nul
if errorlevel 1 (
  echo [X] Copy failed. Close Illustrator and try again.
  pause
  exit /b 1
)
rem Allow Illustrator to load this in-house (unsigned) panel
for %%v in (9 10 11 12 13 14 15) do reg add "HKCU\Software\Adobe\CSXS.%%v" /v PlayerDebugMode /t REG_SZ /d 1 /f >nul
echo.
echo [OK] Installed.
echo      Restart Illustrator, then open:  Window ^> Extensions ^> LAB.PRINT
echo.
pause
