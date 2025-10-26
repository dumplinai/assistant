@echo off
echo Installing Emily Bot Service...
cd /d C:\Users\kevin\dev\assistant
python emily_service.py install
echo Service installed! Starting service...
python emily_service.py start
echo Emily Bot Service is now running!
echo.
echo You can manage the service using manage_service.bat
echo Or check the log file: emily_service.log
pause
