"""Lightweight webhook server for receiving job completion notifications."""

import asyncio
import logging
from aiohttp import web
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class WebhookServer:
    """HTTP webhook server for receiving job completion notifications from the pipeline."""

    def __init__(self, port: int = 8765):
        self.port = port
        self.app = web.Application()
        self.notification_callback: Optional[Callable] = None
        self._setup_routes()

    def _setup_routes(self):
        """Set up HTTP routes."""
        self.app.router.add_post('/job_complete', self.handle_job_completion)
        self.app.router.add_get('/health', self.health_check)

    def set_notification_callback(self, callback: Callable):
        """Set the callback function to trigger when job completes.

        Args:
            callback: Async function that takes (chat_id, message) as arguments
        """
        self.notification_callback = callback

    async def handle_job_completion(self, request):
        """Handle incoming job completion webhook.

        Expected JSON payload:
        {
            "job_id": "uuid",
            "status": "completed" | "failed" | "partial_failure" | "started",
            "chat_id": "telegram_chat_id",
            "username": "creator_username",
            "platform": "instagram" | "tiktok" | "youtube",
            "posts_fetched": 50,
            "posts_saved": 45,
            "posts_requested": 50,
            "errors_found": 5,
            "error": "error message if failed"
        }
        """
        try:
            data = await request.json()

            job_id = data.get('job_id')
            status = data.get('status')
            chat_id = data.get('chat_id')
            username = data.get('username')
            platform = data.get('platform')
            posts_fetched = data.get('posts_fetched', 0)
            posts_saved = data.get('posts_saved', 0)
            posts_requested = data.get('posts_requested', 0)
            errors_found = data.get('errors_found', 0)
            error = data.get('error')

            logger.info(f"Received webhook for job {job_id}: {status}")
            logger.info(f"Stats - Requested: {posts_requested}, Fetched: {posts_fetched}, Saved: {posts_saved}, Errors: {errors_found}")

            # Build notification message based on status
            if status == 'completed':
                # Show actual vs requested to indicate if all posts were processed
                if posts_fetched == posts_requested:
                    message = (
                        f"✅ **Ingestion Complete!**\n\n"
                        f"Creator: @{username}\n"
                        f"Platform: {platform}\n"
                        f"Posts Fetched: {posts_fetched}/{posts_requested}\n"
                        f"Posts Saved: {posts_saved}"
                    )
                else:
                    message = (
                        f"✅ **Ingestion Complete**\n\n"
                        f"Creator: @{username}\n"
                        f"Platform: {platform}\n"
                        f"Posts Fetched: {posts_fetched}/{posts_requested}\n"
                        f"Posts Saved: {posts_saved}\n"
                        f"⚠️ Note: Fetched fewer posts than requested"
                    )
            elif status == 'partial_failure':
                message = (
                    f"⚠️ **Ingestion Partially Failed**\n\n"
                    f"Creator: @{username}\n"
                    f"Platform: {platform}\n"
                    f"Posts Requested: {posts_requested}\n"
                    f"Posts Fetched: {posts_fetched}\n"
                    f"Posts Saved: {posts_saved}\n"
                    f"Errors Found: {errors_found}\n\n"
                    f"Error: {error or 'Multiple errors occurred during processing'}"
                )
            elif status == 'failed':
                message = (
                    f"❌ **Ingestion Failed**\n\n"
                    f"Creator: @{username}\n"
                    f"Platform: {platform}\n"
                    f"Posts Requested: {posts_requested}\n"
                    f"Posts Fetched: {posts_fetched}\n"
                    f"Posts Saved: {posts_saved}\n\n"
                    f"Error: {error or 'Unknown error'}"
                )
            elif status == 'started':
                # Optional: notify when job starts (using posts_requested instead of posts_fetched)
                message = (
                    f"🚀 **Starting Ingestion**\n\n"
                    f"Creator: @{username}\n"
                    f"Platform: {platform}\n"
                    f"Target Posts: {posts_requested}"
                )
            else:
                message = f"⚠️ Unknown status: {status}"

            # Trigger notification via callback
            if self.notification_callback and chat_id:
                # Send notification asynchronously without blocking the response
                asyncio.create_task(self.notification_callback(chat_id, message))
                logger.info(f"Queued notification to chat {chat_id}")
            else:
                logger.warning(f"No callback set or missing chat_id, cannot send notification")

            return web.Response(text="OK", status=200)

        except Exception as e:
            logger.error(f"Error handling webhook: {e}", exc_info=True)
            return web.Response(text=f"Error: {str(e)}", status=500)

    async def health_check(self, request):
        """Simple health check endpoint."""
        return web.Response(text="OK", status=200)

    async def start(self):
        """Start the webhook server."""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, 'localhost', self.port)
        await site.start()
        logger.info(f"✅ Webhook server started on http://localhost:{self.port}")
        logger.info(f"   Health check: http://localhost:{self.port}/health")
        logger.info(f"   Job webhook: http://localhost:{self.port}/job_complete")

        # Keep running indefinitely
        while True:
            await asyncio.sleep(3600)


# Global instance
webhook_server = None


def get_webhook_server(port: int = 8765):
    """Get or create the global webhook server instance."""
    global webhook_server
    if webhook_server is None:
        webhook_server = WebhookServer(port)
    return webhook_server
