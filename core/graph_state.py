"""Graph state schema for LangGraph implementation."""

from typing import TypedDict, Optional, Annotated, List
from langchain_core.messages import BaseMessage


def add_messages(left: List[BaseMessage], right: List[BaseMessage]) -> List[BaseMessage]:
    """Add messages to the conversation history."""
    return left + right


class GraphState(TypedDict):
    """State schema for the LangGraph workflow."""
    
    # Conversation history
    messages: Annotated[List[BaseMessage], add_messages]
    
    # User context
    user_id: int
    chat_id: str
    
    # Routing decision
    next_action: str  # "mongodb", "creator", "respond", "end"
    
    # MongoDB query data
    mongodb_query: Optional[str]
    mongodb_result: Optional[str]
    
    # Creator ingestion data
    creator_params: Optional[dict]  # {platform, username, limit}

    # Email/Excel output data
    output_params: Optional[dict]  # {type: "email"|"excel", ...params}
    output_result: Optional[str]

    # Response data
    final_response: Optional[str]

