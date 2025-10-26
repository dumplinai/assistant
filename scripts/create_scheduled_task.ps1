# PowerShell script to create a scheduled task for Emily Bot
Write-Host "Creating Emily Bot Scheduled Task..." -ForegroundColor Green

# Define task parameters
$TaskName = "EmilyBot"
$TaskDescription = "Emily AI Assistant Telegram Bot with MongoDB Database Access"
$ScriptPath = "C:\Users\kevin\dev\assistant\main.py"
$WorkingDir = "C:\Users\kevin\dev\assistant"
$PythonPath = "python"

# Create the action
$Action = New-ScheduledTaskAction -Execute $PythonPath -Argument $ScriptPath -WorkingDirectory $WorkingDir

# Create the trigger (at startup)
$Trigger = New-ScheduledTaskTrigger -AtStartup

# Create the principal (run as SYSTEM)
$Principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest

# Create the settings
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RunOnlyIfNetworkAvailable

# Register the task
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description $TaskDescription

Write-Host "Emily Bot scheduled task created successfully!" -ForegroundColor Green
Write-Host "The bot will start automatically when Windows boots." -ForegroundColor Cyan
Write-Host "You can manage it in Task Scheduler (taskschd.msc)" -ForegroundColor Cyan

Read-Host "Press Enter to continue"
