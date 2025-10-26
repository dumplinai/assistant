# Emily Bot Background Setup Guide

Emily is now ready to run in the background! Here are your options:

## Option 1: Simple Background Runner (Recommended - No Admin Required)

**Easiest method that doesn't require administrator privileges:**

1. **Start Emily in background:**
   ```bash
   start_emily_background.bat
   ```

2. **Check status:**
   - Log file: `emily_background.log`
   - The bot will auto-restart if it crashes

3. **Stop Emily:**
   - Open Task Manager
   - Find `python.exe` processes running `run_background.py`
   - End the process

## Option 2: Windows Service (Requires Admin)

**For production use with automatic startup:**

1. **Run as Administrator:**
   - Right-click `install_service.ps1`
   - Select "Run with PowerShell"
   - Or run: `powershell -ExecutionPolicy Bypass -File install_service.ps1`

2. **Manage the service:**
   - Use `manage_service.bat` for easy management
   - Or use Services Manager (`services.msc`)

## Option 3: Scheduled Task (Requires Admin)

**For automatic startup without service complexity:**

1. **Run as Administrator:**
   - Right-click `create_scheduled_task.ps1`
   - Select "Run with PowerShell"

2. **Manage in Task Scheduler:**
   - Open Task Scheduler (`taskschd.msc`)
   - Find "EmilyBot" task

## Current Status

✅ **Emily Bot is currently running in the background!**
- PID: 39176
- Log: `emily_background.log`
- Auto-restart: Enabled

## Quick Commands

```bash
# Check if Emily is running
Get-Process python | Where-Object {$_.CommandLine -like "*main.py*"}

# View recent logs
Get-Content emily_background.log -Tail 20

# Start Emily (if not running)
start_emily_background.bat

# Stop Emily (find PID first)
taskkill /PID <PID_NUMBER> /F
```

## Files Created

- `emily_service.py` - Windows service implementation
- `run_background.py` - Simple background runner
- `install_service.ps1` - Service installer (admin required)
- `create_scheduled_task.ps1` - Task scheduler setup (admin required)
- `start_emily_background.bat` - Easy background starter
- `manage_service.bat` - Service management tool
- `emily_background.log` - Background process logs

## Troubleshooting

1. **Bot not responding on Telegram:**
   - Check `emily_background.log` for errors
   - Verify environment variables are set
   - Restart the background process

2. **Service won't install:**
   - Run PowerShell as Administrator
   - Check if pywin32 is installed: `pip install pywin32`

3. **Bot keeps crashing:**
   - Check the log file for error details
   - Verify all dependencies are installed
   - Test manually with `python main.py`

Emily is now running in the background and will automatically restart if it crashes! 🎉
