@echo off
cd /d "%~dp0"
py scripts\build_packs.py %*
if errorlevel 1 echo. & echo SOMETHING WENT WRONG. The files were not rebuilt. Read the message above.
pause
