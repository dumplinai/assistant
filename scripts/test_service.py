"""Test script to verify Emily service works correctly."""

import asyncio
import sys
from pathlib import Path

# Add current directory to path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

from main import main

async def test_emily():
    """Test Emily without service wrapper."""
    print("Testing Emily bot startup...")
    try:
        await main()
    except KeyboardInterrupt:
        print("Test interrupted by user")
    except Exception as e:
        print(f"Test failed: {e}")
        return False
    return True

if __name__ == "__main__":
    print("This will test Emily bot startup. Press Ctrl+C to stop.")
    asyncio.run(test_emily())
