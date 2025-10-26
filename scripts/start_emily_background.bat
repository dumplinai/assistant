@echo off
echo Starting Emily Bot in background...
cd /d C:\Users\kevin\dev\assistant
start /min python run_background.py
echo Emily Bot started in background!
echo Check emily_background.log for status
pause
