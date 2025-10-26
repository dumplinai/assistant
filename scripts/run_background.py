"""Simple background runner for Emily Bot."""

import subprocess
import sys
import os
import time
import logging
from pathlib import Path

# Set up logging
log_file = Path(__file__).parent.parent / 'logs' / 'emily_background.log'
logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_emily():
    """Run Emily bot in a subprocess."""
    try:
        logger.info("Starting Emily bot...")
        
        # Change to the assistant directory (parent of scripts)
        assistant_dir = Path(__file__).parent.parent
        os.chdir(assistant_dir)
        
        # Run the main script
        process = subprocess.Popen(
            [sys.executable, "main.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        logger.info(f"Emily bot started with PID: {process.pid}")
        
        # Monitor the process
        while True:
            return_code = process.poll()
            if return_code is not None:
                logger.error(f"Emily bot process ended with code: {return_code}")
                logger.info("Restarting Emily bot in 5 seconds...")
                time.sleep(5)
                
                # Restart the process
                process = subprocess.Popen(
                    [sys.executable, "main.py"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                logger.info(f"Emily bot restarted with PID: {process.pid}")
            else:
                time.sleep(10)  # Check every 10 seconds
                
    except KeyboardInterrupt:
        logger.info("Stopping Emily bot...")
        if 'process' in locals():
            process.terminate()
        logger.info("Emily bot stopped")
    except Exception as e:
        logger.error(f"Error running Emily bot: {e}")

if __name__ == "__main__":
    print("Emily Bot Background Runner")
    print("==========================")
    print(f"Log file: {log_file}")
    print("Press Ctrl+C to stop")
    print()
    
    run_emily()
