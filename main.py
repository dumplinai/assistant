"""Emily Bot - Main Entry Point

Emily is an AI assistant that can query MongoDB databases through Telegram.
"""

import sys
from pathlib import Path

# Add the current directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Import and run the main function
from core.main import main

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())