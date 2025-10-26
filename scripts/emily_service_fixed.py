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

# Set up proper paths
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

# Set conda environment
os.environ['CONDA_DEFAULT_ENV'] = 'llms'
os.environ['PATH'] = f"C:\\ProgramData\\Anaconda3\\envs\\llms;C:\\ProgramData\\Anaconda3\\envs\\llms\\Scripts;C:\\ProgramData\\Anaconda3\\envs\\llms\\Library\\bin;{os.environ.get('PATH', '')}"

# Change to the correct directory
os.chdir(current_dir)

# Import your main function
from core.main import main

class EmilyServiceFixed(win32serviceutil.ServiceFramework):
    _svc_name_ = "EmilyBotFixed"
    _svc_display_name_ = "Emily Telegram Bot Service (Fixed)"
    _svc_description_ = "Emily AI Assistant Telegram Bot - Independent 24/7 Operation"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)
        
        # Set up logging
        log_file = current_dir / 'logs' / 'emily_service_fixed.log'
        logging.basicConfig(
            filename=str(log_file),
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
    win32serviceutil.HandleCommandLine(EmilyServiceFixed)

