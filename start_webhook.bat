@echo off
REM Start ADW Webhook Server and ngrok
echo Starting ADW Webhook Server with ngrok...
echo.

REM Start ngrok in background
start "ngrok" ngrok http --domain=ostrich-flexible-tahr.ngrok-free.app 8001

REM Wait a moment for ngrok to start
timeout /t 2 /nobreak >nul

REM Start webhook server
echo.
echo Starting webhook server...
echo Press Ctrl+C to stop
echo.
uv run python -m adws.trigger_webhook
