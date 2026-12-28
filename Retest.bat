@echo off
cd /d "%~dp0"
py scripts\retest.py %*
if errorlevel 1 echo. & echo SOMETHING WENT WRONG. Read the message above.
pause
