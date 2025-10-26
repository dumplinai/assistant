"""Creator node - handles async creator ingestion with webhook notifications."""

import logging
import uuid
from typing import Dict, Any
from langchain_core.messages import AIMessage

from ..graph_state import GraphState
from ..creator_tools import get_current_chat_id

logger = logging.getLogger(__name__)


def creator_node(state: GraphState) -> GraphState:
    """Creator node - handles async creator ingestion.

    This node:
    1. Sends immediate start notification
    2. Triggers async bash script with chat_id
    3. Returns immediately (non-blocking)
    4. Webhook server handles completion notifications

    Args:
        state: Current graph state

    Returns:
        Updated graph state
    """
    try:
        # Get creator parameters from state
        creator_params = state.get("creator_params", {})
        if not creator_params:
            logger.warning("No creator parameters provided")
            return {
                **state,
                "next_action": "end",
                "final_response": "Error: No creator parameters provided"
            }
        
        platform = creator_params.get("platform", "instagram")
        username = creator_params.get("username", "")
        limit = creator_params.get("limit", 50)
        
        if not username:
            return {
                **state,
                "next_action": "end",
                "final_response": "Error: No username provided for creator ingestion"
            }
        
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Get chat_id for notifications
        chat_id = get_current_chat_id()
        if not chat_id:
            logger.warning("No chat_id available for creator notifications")
            return {
                **state,
                "next_action": "end",
                "final_response": "Error: Could not determine chat ID for notifications"
            }

        # Send immediate start notification
        start_message = f"🚀 Started: Fetching {limit} posts from {username} on {platform}. I'll notify you when it's complete!"
        
        # Trigger bash script (non-blocking)
        import subprocess
        import threading
        
        def run_pipeline():
            try:
                pipeline_dir = "C:/Users/kevin/dev/dumplin_production/post-data-injestion-pipeline"
                logger.info(f"Starting creator ingestion: job_id={job_id}, platform={platform}, username={username}, limit={limit}")
                logger.info(f"Pipeline directory: {pipeline_dir}")

                # Start process with job ID and chat_id
                # Use Git Bash on Windows instead of WSL
                process = subprocess.Popen(
                    ["C:/Program Files/Git/bin/bash.exe", "run_creator.sh",
                     "--platform", platform,
                     "--username", username,
                     "--limit", str(limit),
                     "--job-id", job_id,
                     "--chat-id", chat_id],
                    cwd=pipeline_dir,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )

                logger.info(f"Process created with PID: {process.pid}")
                logger.info(f"Command: bash run_creator.sh --platform {platform} --username {username} --limit {limit} --job-id {job_id} --chat-id {chat_id}")

                # Wait for process and capture output
                stdout, stderr = process.communicate()

                if stdout:
                    logger.info(f"Pipeline stdout: {stdout}")
                if stderr:
                    logger.error(f"Pipeline stderr: {stderr}")

                if process.returncode != 0:
                    logger.error(f"Pipeline failed with exit code {process.returncode}")
                else:
                    logger.info(f"Pipeline completed successfully for job {job_id}")

            except Exception as e:
                logger.error(f"Error starting creator ingestion process: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Run in background thread
        thread = threading.Thread(target=run_pipeline, daemon=True)
        thread.start()
        
        logger.info(f"Started creator ingestion job {job_id} for {username} on {platform}")
        
        # Return immediately with start notification
        return {
            **state,
            "next_action": "end",
            "final_response": start_message
        }
        
    except Exception as e:
        logger.error(f"Error in Creator node: {e}")
        error_response = f"Error starting creator ingestion: {str(e)}"
        
        return {
            **state,
            "next_action": "end",
            "final_response": error_response
        }


