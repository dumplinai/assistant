"""Graph builder for LangGraph workflow."""

import os
from langgraph.graph import StateGraph, END
from .graph_state import GraphState
from .router import route_decision
from .nodes.emily_node import emily_node
from .nodes.mongodb_node import mongodb_node
from .nodes.creator_node import creator_node
from .nodes.response_node import response_node
from .nodes.output_node import output_node
from .langsmith_utils import is_langsmith_enabled
from .config import config


def build_graph():
    """Build and compile the LangGraph StateGraph.
    
    Returns:
        Compiled LangGraph graph
    """
    # Setup LangSmith tracing
    if is_langsmith_enabled():
        langsmith_config = config.get_langsmith_config()
        if langsmith_config["tracing"] and langsmith_config["api_key"]:
            os.environ["LANGSMITH_API_KEY"] = langsmith_config["api_key"]
            os.environ["LANGSMITH_TRACING"] = "true"
            os.environ["LANGSMITH_PROJECT"] = langsmith_config["project"]
    
    # Create the workflow
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("emily", emily_node)
    workflow.add_node("mongodb", mongodb_node)
    workflow.add_node("creator", creator_node)
    workflow.add_node("response", response_node)
    workflow.add_node("output", output_node)

    # Set entry point
    workflow.set_entry_point("emily")

    # Add conditional edges from Emily
    workflow.add_conditional_edges(
        "emily",
        route_decision,
        {
            "mongodb": "mongodb",
            "creator": "creator",
            "output": "output",
            "end": "response"  # Route to response node for formatting
        }
    )

    # MongoDB goes directly to response node for formatting
    workflow.add_edge("mongodb", "response")

    # Creator ends immediately (notifications handled by background monitor)
    workflow.add_edge("creator", END)

    # Output node (email/excel) ends after processing
    workflow.add_edge("output", END)

    # Response node formats and ends
    workflow.add_edge("response", END)
    
    # Compile the graph
    graph = workflow.compile()
    
    return graph


# Create the graph instance
graph = build_graph()

