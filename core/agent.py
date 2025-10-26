"""LangGraph-based conversational agent for the Telegram Assistant."""

from typing import Dict, Any, List, Optional
from langchain_core.messages import HumanMessage, AIMessage
from .llm_provider import get_llm
from .memory import memory_manager
from .config import config
from .graph_builder import graph


class TelegramAssistant:
    """Main assistant class that handles user interactions using LangGraph."""

    def __init__(self):
        self.llm = get_llm()
        self.graph = graph
        # LangSmith tracing is handled via environment variables in graph_builder

    def _get_chat_id_for_user(self, user_id: int) -> str:
        """Get chat_id for a user (placeholder implementation)."""
        # This should be implemented based on your user management system
        # For now, we'll use the user_id as chat_id
        return str(user_id)

    def process_message(self, user_id: int, message: str) -> str:
        """Process a user message using LangGraph and return a response."""
        try:
            # Get chat_id for the user
            chat_id = self._get_chat_id_for_user(user_id)

            # Load conversation history from memory
            memory_vars = memory_manager.get_memory_variables(user_id)
            history = memory_vars.get("history", [])

            # Build message list with history (keep only last 5 messages for context window)
            messages = []

            # Add history messages (limited to last 5)
            if history:
                # Take only the last 5 messages (or fewer if not enough history)
                recent_history = history[-5:] if len(history) > 5 else history
                for msg in recent_history:
                    if isinstance(msg, (HumanMessage, AIMessage)):
                        messages.append(msg)

            # Add current user message
            messages.append(HumanMessage(content=message))

            # Create initial state for the graph
            initial_state = {
                "messages": messages,
                "user_id": user_id,
                "chat_id": chat_id,
                "next_action": None,
                "mongodb_query": None,
                "mongodb_result": None,
                "creator_params": None,
                "final_response": None
            }

            # Invoke the graph
            result = self.graph.invoke(initial_state)

            # Extract the final response
            final_response = result.get("final_response")
            if not final_response:
                # If no final response, get the last AI message
                result_messages = result.get("messages", [])
                if result_messages and isinstance(result_messages[-1], AIMessage):
                    final_response = result_messages[-1].content
                else:
                    final_response = "I'm sorry, I couldn't process your request properly."

            # CRITICAL: Save the conversation to memory for future context
            # This ensures follow-up questions work properly
            memory_manager.save_context(
                user_id,
                {"input": message},
                {"output": final_response}
            )

            return final_response
            
        except Exception as e:
            error_msg = f"I encountered an error: {str(e)}"
            print(f"Error processing message for user {user_id}: {e}")
            return error_msg
    
    def clear_conversation(self, user_id: int) -> str:
        """Clear the conversation history for a user."""
        memory_manager.clear_memory(user_id)
        return "Conversation history cleared. How can I help you?"
    
    def get_conversation_summary(self, user_id: int) -> str:
        """Get a summary of the conversation history."""
        memory_vars = memory_manager.get_memory_variables(user_id)
        history = memory_vars.get("history", [])
        
        if not history:
            return "No conversation history found."
        
        return f"Conversation has {len(history)} messages."


# Global assistant instance
assistant = TelegramAssistant()
