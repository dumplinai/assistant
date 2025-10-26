"""MongoDB node - handles database queries."""

import logging
from typing import Dict, Any
from langchain_core.messages import AIMessage

from ..graph_state import GraphState
from tools.mongodb_agent import create_mongodb_agent
from ..config import config

logger = logging.getLogger(__name__)


def mongodb_node(state: GraphState) -> GraphState:
    """MongoDB node - executes database queries.

    This node:
    1. Takes the query from the state
    2. Executes it using the existing MongoDBAgent
    3. Returns the results to be formatted by the response node

    Args:
        state: Current graph state

    Returns:
        Updated graph state with MongoDB results
    """
    try:
        # Get the query from state
        query = state.get("mongodb_query", "")
        if not query:
            logger.warning("No MongoDB query provided")
            return {
                **state,
                "mongodb_result": "No query provided",
                "final_response": "No query provided",
                "next_action": "end"
            }

        # Get LangSmith config for MongoDB agent
        langsmith_config = config.get_langsmith_config()

        # Create MongoDB agent
        mongodb_agent = create_mongodb_agent(
            anthropic_api_key=config.anthropic_api_key,
            model="claude-3-5-sonnet-20241022",
            langsmith_config=langsmith_config
        )

        # Execute the query
        logger.info(f"Executing MongoDB query: {query}")
        result = mongodb_agent.query(query)

        # Add result to messages
        messages = state["messages"]
        messages.append(AIMessage(content=result))

        # Store the result in state and set as final_response for formatting
        return {
            **state,
            "messages": messages,
            "mongodb_result": result,
            "final_response": result,
            "next_action": "end"
        }

    except Exception as e:
        logger.error(f"Error in MongoDB node: {e}")
        error_result = f"Error executing MongoDB query: {str(e)}"

        # Add error to messages
        messages = state["messages"]
        messages.append(AIMessage(content=error_result))

        return {
            **state,
            "messages": messages,
            "mongodb_result": error_result,
            "final_response": error_result,
            "next_action": "end"
        }
