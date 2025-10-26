"""LangChain tools for creator ingestion with HTTP webhook notifications."""

import asyncio
import uuid
import logging
from typing import Optional

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
async def fetch_creator_posts(platform: str, creator_username: str, limit: int = 50) -> str:
    """Fetch posts from a social media creator in the background.

    Emily will be notified automatically when the ingestion completes via HTTP webhook.

    Args:
        platform: instagram, tiktok, or youtube
        creator_username: Creator's username
        limit: Number of posts to fetch (default 50)

    Returns:
        Acknowledgment message
    """
    # Generate unique job ID
    job_id = str(uuid.uuid4())

    # Get chat_id from conversation context
    chat_id = get_current_chat_id()
    if not chat_id:
        return "ERROR: Could not determine chat ID. Please try again."

    pipeline_dir = "C:/Users/kevin/dev/dumplin_production/post-data-injestion-pipeline"

    try:
        # Start process with job ID and chat_id for webhook callback
        process = await asyncio.create_subprocess_exec(
            "bash", "run_creator.sh",
            "--platform", platform,
            "--username", creator_username,
            "--limit", str(limit),
            "--job-id", job_id,
            "--chat-id", chat_id,  # Pass chat_id to script for webhook
            cwd=pipeline_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        # Don't wait - return immediately
        return f"STARTED: I'm fetching {limit} posts from {creator_username} on {platform}. I'll notify you when it's done!"

    except Exception as e:
        logger.error(f"Error starting creator ingestion: {e}")
        return f"ERROR: Sorry, I couldn't start the ingestion for {creator_username}. Error: {str(e)}"


# Global variable to store current chat_id
_current_chat_id = None


def get_current_chat_id() -> Optional[str]:
    """Get the chat_id for the current conversation."""
    return _current_chat_id


def set_chat_id_extractor(extractor_func):
    """Set the function to extract chat_id from conversation context."""
    global get_current_chat_id
    get_current_chat_id = extractor_func


# List of all creator tools
creator_tools = [fetch_creator_posts]
