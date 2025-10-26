"""Main entry point for the Telegram LangChain Assistant."""

import logging
import asyncio
from .telegram_bot import telegram_bot
from .config import config
from .agent import assistant

# MongoDB tool import moved to avoid circular imports

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def setup_langgraph_system():
    """Setup LangGraph system - no additional setup needed."""
    logger.info("Setting up LangGraph system...")
    
    try:
        # The LangGraph system is already initialized in the assistant
        # All nodes (Emily, MongoDB, Creator) are ready to use
        logger.info("LangGraph system ready - Emily, MongoDB, and Creator nodes initialized")
        logger.info("Database integration: Available via MongoDB node")
        logger.info("Creator ingestion: Available via Creator node with dual notifications")
        
    except Exception as e:
        logger.error(f"Failed to setup LangGraph system: {e}")
        raise




async def main():
    """Main function to run the bot."""
    try:
        # Initialize LangSmith FIRST, before any LangChain operations
        logger.info("Step 1: Initializing LangSmith...")
        from .langsmith_utils import initialize_langsmith
        initialize_langsmith()
        logger.info("LangSmith initialized")

        logger.info("Step 2: Starting Telegram LangGraph Assistant...")

        # Setup LangGraph system
        logger.info("Step 3: Setting up LangGraph system...")
        await setup_langgraph_system()
        logger.info("LangGraph system setup complete")

        # Initialize webhook server
        logger.info("Step 4: Initializing webhook server...")
        from .webhook_server import get_webhook_server
        webhook_server = get_webhook_server(port=8765)

        # Set callback to send Telegram messages
        webhook_server.set_notification_callback(telegram_bot.send_proactive_message)

        # Start webhook server in background
        asyncio.create_task(webhook_server.start())
        logger.info("Webhook server started in background")

        # Run the Telegram bot
        logger.info("Step 5: Running Telegram bot...")
        await telegram_bot.run()

    except Exception as e:
        logger.error(f"Failed to start bot: {e}")
        raise
    finally:
        # Cleanup
        logger.info("Cleaning up...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot crashed: {e}")
        raise
