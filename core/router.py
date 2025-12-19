"""Router logic for LangGraph workflow."""

from .graph_state import GraphState


def route_decision(state: GraphState) -> str:
    """Route based on Emily's decision in the state.

    Args:
        state: Current graph state

    Returns:
        Next node to execute: "mongodb", "creator", "output", or "end"
    """
    next_action = state.get("next_action", "respond")

    if next_action == "mongodb":
        return "mongodb"
    elif next_action == "creator":
        return "creator"
    elif next_action == "output":
        return "output"
    else:
        return "end"



