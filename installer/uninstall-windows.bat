@echo off
set "DEST=%APPDATA%\Adobe\CEP\extensions\com.lab.print"
if exist "%DEST%" rmdir /s /q "%DEST%"
echo [OK] LAB.PRINT removed. Restart Illustrator.
pause
