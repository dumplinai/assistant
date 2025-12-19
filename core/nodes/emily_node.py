"""Emily node - reasoning agent that can use tools or respond directly."""

import logging
from typing import Dict, Any
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from ..graph_state import GraphState
from ..llm_provider import get_llm
from ..memory import memory_manager

logger = logging.getLogger(__name__)


def emily_node(state: GraphState) -> GraphState:
    """Emily node - reasoning agent that decides when to use tools.

    This node uses Emily as a reasoning agent who can:
    1. Think through the user's request
    2. Decide if she needs to use tools (MongoDB query, Creator ingestion)
    3. Respond directly when tools aren't needed

    Args:
        state: Current graph state

    Returns:
        Updated graph state
    """
    user_id = state["user_id"]
    messages = state["messages"]

    # Get the latest user message
    user_message = messages[-1].content if messages else ""

    # Get user's memory for context
    memory = memory_manager.get_memory(user_id)

    # Create conversation context from messages (already includes history)
    history_text = ""
    if len(messages) > 1:
        for msg in messages[:-1]:
            if isinstance(msg, HumanMessage):
                history_text += f"Human: {msg.content}\n"
            elif isinstance(msg, AIMessage):
                history_text += f"AI: {msg.content}\n"
        history_text += "\n"

    # Get LLM
    llm = get_llm()

    try:
        # Create reasoning prompt
        system_prompt = """You are Emily, a helpful AI assistant with access to tools. You can think step-by-step and decide when to use tools.

AVAILABLE TOOLS:
1. **mongodb_query** - Query the database for information about creators, posts, restaurants, analytics, etc.
   - Use when: User asks about data, wants to find information in the database, needs analytics
   - Examples: "show me posts from X", "find restaurants in Miami", "what's the engagement rate?"

2. **creator_ingestion** - Fetch and process posts from social media creators
   - Use when: User wants to process/fetch/ingest creator content
   - Examples: "process creator iviethefoodie", "fetch posts from @username", "ingest 50 posts from X"
   - Required info: username, platform (instagram/tiktok/youtube), limit (number of posts)

3. **send_email** - Send an email with optional attachments
   - Use when: User wants to send an email, email a report, or share data via email
   - Examples: "email me the results", "send this to john@example.com", "email the report"
   - Required info: recipient email, subject, body content
   - Can attach Excel files or other documents

4. **create_excel** - Create an Excel spreadsheet with data
   - Use when: User wants to export data to Excel, create a spreadsheet, or generate a report file
   - Examples: "export to excel", "create a spreadsheet", "make an excel report"
   - Required info: filename, data (as 2D array with headers)

5. **email_with_excel** - Create an Excel report and email it
   - Use when: User wants to create a report and email it in one step
   - Examples: "email me an excel with the top creators", "send me a spreadsheet of restaurants"
   - Combines Excel creation with email sending

YOUR REASONING PROCESS:
1. Understand what the user is asking
2. Check conversation history for context (pronouns like "it", "that creator", "them" refer to previous mentions)
3. Decide if you need a tool:
   - If querying/finding existing data → use mongodb_query
   - If ingesting/processing new creator content → use creator_ingestion
   - If exporting to Excel/spreadsheet → use create_excel
   - If sending email → use send_email
   - If creating and emailing a report → use email_with_excel
   - If general conversation, questions, explanations → respond directly
4. Respond naturally and helpfully

IMPORTANT: Always consider conversation history. If user says "process that creator", look at previous messages to identify which creator."""

        # Create the reasoning prompt with history
        reasoning_prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", f"""Previous conversation:
{history_text}

Current message: {user_message}

Think through this step by step:
1. What is the user asking for?
2. Do I need to use a tool? Which one?
3. If tool needed, what are the parameters?
4. If no tool needed, what should I respond?

Provide your reasoning and decision in this format:

REASONING: [your thinking process]

DECISION: [mongodb_query | creator_ingestion | send_email | create_excel | email_with_excel | respond_directly]

PARAMETERS (if using creator_ingestion):
username: [the creator's username/handle]
platform: [instagram/tiktok/youtube]
limit: [number of posts]

PARAMETERS (if using send_email):
to: [recipient email address]
subject: [email subject]
body: [email body content]

PARAMETERS (if using create_excel):
filename: [name of the excel file]
data: [describe what data to include - will be formatted as 2D array]

PARAMETERS (if using email_with_excel):
to: [recipient email address]
subject: [email subject]
body: [email body content]
excel_filename: [name of the excel file]
excel_data: [describe what data to include]

RESPONSE (if responding directly):
[your response here]

IMPORTANT: When extracting parameters, use the conversation history to resolve references like "that creator" or "them".""")
        ])

        # Get Emily's reasoning
        reasoning_response = llm.invoke(reasoning_prompt.format_messages())
        reasoning_text = reasoning_response.content if hasattr(reasoning_response, 'content') else str(reasoning_response)

        logger.info(f"Emily's reasoning: {reasoning_text}")

        # Parse the decision
        next_action = "respond"  # default
        creator_params = None
        mongodb_query = None
        output_params = None

        if "DECISION: mongodb_query" in reasoning_text or "DECISION: mongodb" in reasoning_text:
            next_action = "mongodb"
            mongodb_query = user_message
        elif "DECISION: creator_ingestion" in reasoning_text or "DECISION: creator" in reasoning_text:
            next_action = "creator"
            # Extract creator parameters directly from Emily's reasoning
            creator_params = _parse_parameters_from_reasoning(reasoning_text)
        elif "DECISION: email_with_excel" in reasoning_text:
            next_action = "output"
            output_params = _parse_email_excel_params(reasoning_text)
            output_params["type"] = "email_with_excel"
        elif "DECISION: send_email" in reasoning_text or "DECISION: email" in reasoning_text:
            next_action = "output"
            output_params = _parse_email_params(reasoning_text)
            output_params["type"] = "email"
        elif "DECISION: create_excel" in reasoning_text or "DECISION: excel" in reasoning_text:
            next_action = "output"
            output_params = _parse_excel_params(reasoning_text)
            output_params["type"] = "excel"
        else:
            next_action = "respond"
            # Extract the response from reasoning
            if "RESPONSE:" in reasoning_text:
                response_text = reasoning_text.split("RESPONSE:")[1].strip()
            else:
                # Fallback: use the whole reasoning as response
                response_text = reasoning_text

            # Add response to messages
            new_messages = messages + [AIMessage(content=response_text)]

            # Memory will be saved in agent.py after graph completes
            return {
                **state,
                "messages": new_messages,
                "next_action": "end",
                "final_response": response_text
            }

        # If routing to another node, prepare the state
        return {
            **state,
            "next_action": next_action,
            "creator_params": creator_params,
            "mongodb_query": mongodb_query,
            "output_params": output_params
        }

    except Exception as e:
        logger.error(f"Error in Emily node: {e}")
        error_response = "I'm sorry, I encountered an error processing your request. Please try again."

        # Add error response to messages
        new_messages = messages + [AIMessage(content=error_response)]

        return {
            **state,
            "messages": new_messages,
            "next_action": "end",
            "final_response": error_response
        }


def _parse_parameters_from_reasoning(reasoning_text: str) -> Dict[str, Any]:
    """Parse creator parameters from Emily's reasoning output.

    Args:
        reasoning_text: Emily's structured reasoning output

    Returns:
        Dictionary with platform, username, and limit
    """
    import re

    # Default values
    params = {
        "platform": "instagram",
        "username": "",
        "limit": 50
    }

    # Extract username
    username_match = re.search(r'username:\s*([a-zA-Z0-9_.@]+)', reasoning_text, re.IGNORECASE)
    if username_match:
        params["username"] = username_match.group(1).replace("@", "").strip()

    # Extract platform
    platform_match = re.search(r'platform:\s*(instagram|tiktok|youtube)', reasoning_text, re.IGNORECASE)
    if platform_match:
        params["platform"] = platform_match.group(1).lower().strip()

    # Extract limit
    limit_match = re.search(r'limit:\s*(\d+)', reasoning_text, re.IGNORECASE)
    if limit_match:
        params["limit"] = int(limit_match.group(1))

    return params


def _extract_creator_params_with_context(message: str, history: str, reasoning: str) -> Dict[str, Any]:
    """Extract creator parameters from user message with context awareness.

    Args:
        message: Current user's message
        history: Conversation history
        reasoning: Emily's reasoning text which may contain extracted info

    Returns:
        Dictionary with platform, username, and limit
    """
    import re

    # Default values
    platform = "instagram"
    username = ""
    limit = 50

    # First, try to extract from the reasoning text (Emily may have identified the creator)
    if "username:" in reasoning.lower() or "creator:" in reasoning.lower():
        username_match = re.search(r'(?:username|creator)[:\s]+([a-zA-Z0-9_.]+)', reasoning, re.IGNORECASE)
        if username_match:
            username = username_match.group(1).replace("@", "")

    # If username not found in reasoning, try current message
    if not username:
        username = _extract_creator_params(message).get("username", "")

    # If still no username, check history for recent mentions
    if not username and history:
        # Look for usernames mentioned in recent history
        # Focus on patterns that indicate creator names
        username_patterns = [
            r'(?:posts? for|about|from)\s+(?:creator\s+)?([a-zA-Z0-9_.]+)',  # "posts for creator X" or "about X"
            r'process\s+(?:creator\s+)?([a-zA-Z0-9_.]+)',  # "process creator X"
            r'@([a-zA-Z0-9_.]+)',  # "@username"
            r'(?:username|creator)[:\s]+([a-zA-Z0-9_.]+)',  # "creator: X" or "username: X"
            r'fetch\s+(?:posts\s+from\s+)?([a-zA-Z0-9_.]+)',  # "fetch posts from X"
            r'ingest\s+(?:creator\s+)?([a-zA-Z0-9_.]+)'  # "ingest creator X"
        ]

        # Search backwards through history (most recent first)
        history_lines = history.strip().split('\n')
        for line in reversed(history_lines):
            # Only look in Human messages for creator mentions
            if line.startswith('Human:'):
                for pattern in username_patterns:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match:
                        potential_username = match.group(1).replace("@", "")
                        # Filter out common words that aren't usernames
                        if potential_username.lower() not in ['it', 'that', 'this', 'them', 'they', 'posts', 'post', 'creator']:
                            username = potential_username
                            break
                if username:
                    break

    # Extract platform from reasoning, message, or history
    platform_patterns = [
        r"(?:on|from|platform[:\s]+)\s*(instagram|tiktok|youtube)",
        r"(instagram|tiktok|youtube)\s+(?:for|with|creator)"
    ]

    for text in [reasoning, message, history]:
        for pattern in platform_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                platform = match.group(1).lower()
                break
        if platform != "instagram":  # Found a platform
            break

    # Extract limit from reasoning, message, or history
    limit_patterns = [
        r"(?:limit|for)[:\s]+(\d+)\s*posts?",
        r"(\d+)\s*posts?"
    ]

    for text in [reasoning, message, history]:
        for pattern in limit_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                limit = int(match.group(1))
                break
        if limit != 50:  # Found a limit
            break

    return {
        "platform": platform,
        "username": username,
        "limit": limit
    }


def _extract_creator_params(message: str) -> Dict[str, Any]:
    """Extract creator parameters from user message.
    
    Args:
        message: User's message
        
    Returns:
        Dictionary with platform, username, and limit
    """
    import re
    
    # Default values
    platform = "instagram"
    username = ""
    limit = 50
    
    # Extract platform
    platform_patterns = [
        r"(?:on|from)\s+(instagram|tiktok|youtube)",
        r"(instagram|tiktok|youtube)\s+(?:for|with)",
        r"platform[:\s]+(instagram|tiktok|youtube)"
    ]
    
    for pattern in platform_patterns:
        match = re.search(pattern, message.lower())
        if match:
            platform = match.group(1)
            break
    
    # Extract username - more specific patterns first
    username_patterns = [
        r"fetch\s+creator\s+post\s+for\s+([a-zA-Z0-9_.]+)",  # "fetch creator post for iviethefoodie"
        r"process\s+creator\s+([a-zA-Z0-9_.]+)",  # "process creator iviethefoodie"
        r"fetch\s+posts\s+from\s+([a-zA-Z0-9_.]+)",  # "fetch posts from iviethefoodie"
        r"process\s+([a-zA-Z0-9_.]+)",  # "process iviethefoodie"
        r"@([a-zA-Z0-9_.]+)",  # "@iviethefoodie"
        r"username[:\s]+([a-zA-Z0-9_.]+)"  # "username: iviethefoodie"
    ]
    
    for pattern in username_patterns:
        match = re.search(pattern, message.lower())
        if match:
            username = match.group(1).replace("@", "")
            break
    
    # Extract limit
    limit_patterns = [
        r"for\s+(\d+)\s+post",  # "for 15 post" (singular)
        r"for\s+(\d+)\s+posts",  # "for 15 posts" (plural)
        r"(\d+)\s+post",  # "15 post" (singular)
        r"(\d+)\s+posts",  # "15 posts" (plural)
        r"limit[:\s]+(\d+)"  # "limit: 15"
    ]
    
    for pattern in limit_patterns:
        match = re.search(pattern, message.lower())
        if match:
            limit = int(match.group(1))
            break

    return {
        "platform": platform,
        "username": username,
        "limit": limit
    }


def _parse_email_params(reasoning_text: str) -> Dict[str, Any]:
    """Parse email parameters from Emily's reasoning output.

    Args:
        reasoning_text: Emily's structured reasoning output

    Returns:
        Dictionary with to, subject, body
    """
    import re

    params = {
        "to": "",
        "subject": "",
        "body": ""
    }

    # Extract recipient email
    to_match = re.search(r'to:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if to_match:
        params["to"] = to_match.group(1).strip()

    # Extract subject
    subject_match = re.search(r'subject:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if subject_match:
        params["subject"] = subject_match.group(1).strip()

    # Extract body
    body_match = re.search(r'body:\s*([^\n]+(?:\n(?!(?:to|subject|filename|data|excel):)[^\n]+)*)', reasoning_text, re.IGNORECASE)
    if body_match:
        params["body"] = body_match.group(1).strip()

    return params


def _parse_excel_params(reasoning_text: str) -> Dict[str, Any]:
    """Parse Excel parameters from Emily's reasoning output.

    Args:
        reasoning_text: Emily's structured reasoning output

    Returns:
        Dictionary with filename, data description
    """
    import re

    params = {
        "filename": "report.xlsx",
        "data": [],
        "data_description": ""
    }

    # Extract filename
    filename_match = re.search(r'filename:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if filename_match:
        params["filename"] = filename_match.group(1).strip()

    # Extract data description
    data_match = re.search(r'data:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if data_match:
        params["data_description"] = data_match.group(1).strip()

    return params


def _parse_email_excel_params(reasoning_text: str) -> Dict[str, Any]:
    """Parse combined email with Excel parameters from Emily's reasoning output.

    Args:
        reasoning_text: Emily's structured reasoning output

    Returns:
        Dictionary with email and excel sub-dictionaries
    """
    import re

    params = {
        "email": {
            "to": "",
            "subject": "",
            "body": ""
        },
        "excel": {
            "filename": "report.xlsx",
            "data": [],
            "data_description": ""
        }
    }

    # Extract email recipient
    to_match = re.search(r'to:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if to_match:
        params["email"]["to"] = to_match.group(1).strip()

    # Extract email subject
    subject_match = re.search(r'subject:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if subject_match:
        params["email"]["subject"] = subject_match.group(1).strip()

    # Extract email body
    body_match = re.search(r'body:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if body_match:
        params["email"]["body"] = body_match.group(1).strip()

    # Extract excel filename
    excel_filename_match = re.search(r'excel_filename:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if excel_filename_match:
        params["excel"]["filename"] = excel_filename_match.group(1).strip()

    # Extract excel data description
    excel_data_match = re.search(r'excel_data:\s*([^\n]+)', reasoning_text, re.IGNORECASE)
    if excel_data_match:
        params["excel"]["data_description"] = excel_data_match.group(1).strip()

    return params
