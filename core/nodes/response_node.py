"""Response node - formats AI responses to be Telegram-friendly."""

import logging
import re
from typing import Dict, Any
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate

from ..graph_state import GraphState
from ..llm_provider import get_llm

logger = logging.getLogger(__name__)


def response_node(state: GraphState) -> GraphState:
    """Format the AI response to be concise and Telegram-friendly.

    This node:
    1. Takes the AI's response from the final_response field
    2. Reformats it to be more concise and readable on Telegram
    3. Breaks long responses into bullet points or shorter paragraphs
    4. Uses Telegram markdown formatting

    Args:
        state: Current graph state

    Returns:
        Updated graph state with formatted response
    """
    final_response = state.get("final_response")

    if not final_response:
        logger.warning("No final_response found in state")
        return state

    try:
        # Get LLM for formatting
        llm = get_llm()

        # Create formatting prompt
        formatting_prompt = PromptTemplate(
            input_variables=["response"],
            template="""You are a Telegram message formatter. Your job is to take AI responses and make them concise, readable, and Telegram-friendly.

RULES:
1. Keep responses SHORT and CONCISE (max 2-3 short paragraphs or 5-6 bullet points)
2. Use bullet points (•) for lists instead of long paragraphs
3. Break up long text into short, digestible chunks
4. Use Telegram markdown for formatting:
   - *bold* for emphasis
   - _italic_ for secondary emphasis
   - `code` for technical terms
5. Remove unnecessary verbosity and filler words
6. Get straight to the point
7. If the response is already short (under 200 words), keep it mostly as-is but improve formatting

ORIGINAL RESPONSE:
{response}

FORMATTED TELEGRAM-FRIENDLY RESPONSE:"""
        )

        # Format the response
        formatting_input = formatting_prompt.format(response=final_response)
        formatted = llm.invoke(formatting_input)
        formatted_text = formatted.content if hasattr(formatted, 'content') else str(formatted)

        # Additional post-processing for Telegram compatibility
        formatted_text = _post_process_telegram_format(formatted_text)

        # Update messages with formatted response
        messages = state["messages"]
        # Replace the last AI message if it exists
        if messages and isinstance(messages[-1], AIMessage):
            messages[-1] = AIMessage(content=formatted_text)
        else:
            messages.append(AIMessage(content=formatted_text))

        return {
            **state,
            "messages": messages,
            "final_response": formatted_text,
            "next_action": "end"
        }

    except Exception as e:
        logger.error(f"Error in response node: {e}")
        # If formatting fails, return original response
        return state


def _post_process_telegram_format(text: str) -> str:
    """Apply additional Telegram-specific formatting rules.

    Args:
        text: The text to format

    Returns:
        Formatted text optimized for Telegram
    """
    # Ensure proper spacing after bullet points
    text = re.sub(r'•(\S)', r'• \1', text)

    # Limit consecutive newlines to 2
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Remove leading/trailing whitespace
    text = text.strip()

    # Ensure bullet points are on new lines
    text = re.sub(r'([^\n])•', r'\1\n•', text)

    # Fix bold/italic markdown if using ** or __ (convert to Telegram format)
    text = re.sub(r'\*\*(.+?)\*\*', r'*\1*', text)
    text = re.sub(r'__(.+?)__', r'_\1_', text)

    # Ensure we don't exceed Telegram's message limit (4096 chars)
    if len(text) > 4000:
        text = text[:3950] + "\n\n_...message truncated for length_"

    return text
