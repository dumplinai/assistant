import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import sys
import os
import time
import asyncio
import logging
from pathlib import Path

# Add the parent directory to Python path (where core module is located)
current_dir = Path(__file__).parent.parent  # Go up one level to assistant directory
sys.path.insert(0, str(current_dir))

# Import your main function
from core.main import main

class EmilyService(win32serviceutil.ServiceFramework):
    _svc_name_ = "EmilyBot"
    _svc_display_name_ = "Emily Telegram Bot Service"
    _svc_description_ = "Emily AI Assistant Telegram Bot with MongoDB Database Access"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)
        
        # Set up logging
        logging.basicConfig(
            filename=str(current_dir / 'emily_service.log'),
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)

    def SvcStop(self):
        self.logger.info("Emily service stopping...")
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)

    def SvcDoRun(self):
        self.logger.info("Emily service starting...")
        servicemanager.LogMsg(servicemanager.EVENTLOG_INFORMATION_TYPE,
                              servicemanager.PYS_SERVICE_STARTED,
                              (self._svc_name_, ''))
        self.main()

    def main(self):
        try:
            self.logger.info("Starting Emily bot...")
            asyncio.run(main())
        except Exception as e:
            self.logger.error(f"Emily service error: {e}")
            servicemanager.LogErrorMsg(f"Emily service error: {e}")

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(EmilyService)
