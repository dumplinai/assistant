@echo off
echo Emily Bot Service Manager
echo.
echo 1. Start Service
echo 2. Stop Service
echo 3. Restart Service
echo 4. Remove Service
echo 5. Check Status
echo 6. View Logs
echo.
set /p choice="Enter your choice (1-6): "

cd /d C:\Users\kevin\dev\assistant

if "%choice%"=="1" (
    echo Starting service...
    python emily_service.py start
) else if "%choice%"=="2" (
    echo Stopping service...
    python emily_service.py stop
) else if "%choice%"=="3" (
    echo Restarting service...
    python emily_service.py stop
    timeout /t 2
    python emily_service.py start
) else if "%choice%"=="4" (
    echo Removing service...
    python emily_service.py stop
    python emily_service.py remove
) else if "%choice%"=="5" (
    echo Checking service status...
    sc query EmilyBot
) else if "%choice%"=="6" (
    echo Opening log file...
    notepad emily_service.log
) else (
    echo Invalid choice!
)

echo.
pause
