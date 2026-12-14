@echo off
rem Burn CD+G for Windows: double-click this file to burn the songs in "Songs to burn" to a CD-R.
rem The work is done by windows\burn.ps1; see READ ME.txt.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows\burn.ps1" -Root "%~dp0."
if errorlevel 1 pause
