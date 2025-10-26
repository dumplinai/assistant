"""Telegram bot handlers for the LangChain Assistant."""

import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from .agent import assistant
from .config import config
from .creator_tools import set_chat_id_extractor

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class TelegramBot:
    """Main Telegram bot class."""
    
    def __init__(self):
        self.application = None
        self.bot_token = config.telegram_bot_token
        self.bot = None  # Will be set when application is created
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /start command."""
        user = update.effective_user
        welcome_message = (
            f"Hello {user.first_name}! I'm Emily, your AI assistant. "
            "I can help you with various tasks and remember our conversation. "
            "Just send me a message and I'll do my best to help!\n\n"
            "Available commands:\n"
            "/start - Start a new conversation\n"
            "/clear - Clear conversation history\n"
            "/status - Check conversation status"
        )
        await update.message.reply_text(welcome_message)
    
    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /clear command."""
        user_id = update.effective_user.id
        response = assistant.clear_conversation(user_id)
        await update.message.reply_text(response)
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /status command."""
        user_id = update.effective_user.id
        response = assistant.get_conversation_summary(user_id)
        await update.message.reply_text(response)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle regular text messages."""
        user_id = update.effective_user.id
        chat_id = str(update.effective_chat.id)
        message_text = update.message.text
        
        # Set chat_id for creator tools
        self._set_current_chat_id(chat_id)
        
        # Show typing indicator
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        
        try:
            # Process the message through the assistant
            response = assistant.process_message(user_id, message_text)
            
            # Send the response
            await update.message.reply_text(response)
            
        except Exception as e:
            logger.error(f"Error processing message from user {user_id}: {e}")
            error_message = "I'm sorry, I encountered an error processing your message. Please try again."
            await update.message.reply_text(error_message)
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle errors."""
        logger.error(f"Update {update} caused error {context.error}")
    
    def _set_current_chat_id(self, chat_id: str) -> None:
        """Set the current chat_id for creator tools."""
        # Store chat_id in a way that creator tools can access it
        # We'll use a simple global variable approach for now
        import core.creator_tools as creator_tools_module
        creator_tools_module._current_chat_id = chat_id
    
    def _get_current_chat_id(self) -> str:
        """Get the current chat_id for creator tools."""
        import core.creator_tools as creator_tools_module
        return getattr(creator_tools_module, '_current_chat_id', None)
    
    async def send_proactive_message(self, chat_id: str, message: str) -> None:
        """Send a proactive message to a user."""
        try:
            if self.bot:
                await self.bot.send_message(chat_id=chat_id, text=message)
                logger.info(f"Sent proactive message to {chat_id}")
            else:
                logger.warning("Bot not initialized, cannot send proactive message")
        except Exception as e:
            logger.error(f"Error sending proactive message to {chat_id}: {e}")
    
    def setup_handlers(self) -> None:
        """Set up all bot handlers."""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("clear", self.clear_command))
        self.application.add_handler(CommandHandler("status", self.status_command))
        
        # Message handler for text messages
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Error handler
        self.application.add_error_handler(self.error_handler)
    
    async def run(self) -> None:
        """Run the bot."""
        # Create application with explicit configuration
        self.application = Application.builder().token(self.bot_token).build()
        
        # Get bot instance for proactive messaging
        self.bot = self.application.bot

        # Set up handlers
        self.setup_handlers()

        # Set up chat_id extractor for creator tools
        set_chat_id_extractor(self._get_current_chat_id)

        # Start the bot
        logger.info("Starting Telegram bot...")
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()

        logger.info("Bot is running. Press Ctrl+C to stop.")

        # Keep the bot running
        try:
            # Use stop_signal to wait for shutdown
            import asyncio
            stop_event = asyncio.Event()

            # Wait indefinitely until interrupted
            await stop_event.wait()
        except (KeyboardInterrupt, asyncio.CancelledError):
            logger.info("Bot stopped by user")
        finally:
            await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()


# Global bot instance
telegram_bot = TelegramBot()
