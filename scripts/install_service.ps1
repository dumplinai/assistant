# PowerShell script to install Emily service with admin privileges
Write-Host "Installing Emily Bot Service..." -ForegroundColor Green

# Change to the assistant directory
Set-Location "C:\Users\kevin\dev\assistant"

# Install the service
Write-Host "Installing service..." -ForegroundColor Yellow
python emily_service.py install

# Start the service
Write-Host "Starting service..." -ForegroundColor Yellow
python emily_service.py start

Write-Host "Emily Bot Service installation complete!" -ForegroundColor Green
Write-Host "You can manage the service using manage_service.bat" -ForegroundColor Cyan
Write-Host "Or check the log file: emily_service.log" -ForegroundColor Cyan

Read-Host "Press Enter to continue"
