"""Memory management for the Telegram LangChain Assistant."""

from typing import Dict, Optional
try:
    from langchain_classic.memory import ConversationBufferMemory
    from langchain_classic.schema import BaseMemory
except ImportError:
    from langchain.memory import ConversationBufferMemory
    from langchain.schema import BaseMemory


class MemoryManager:
    """Manages conversation memory for multiple users."""
    
    def __init__(self):
        self._memories: Dict[int, ConversationBufferMemory] = {}
    
    def get_memory(self, user_id: int) -> ConversationBufferMemory:
        """Get or create memory for a specific user."""
        if user_id not in self._memories:
            self._memories[user_id] = ConversationBufferMemory(
                memory_key="history",
                return_messages=True
            )
        return self._memories[user_id]
    
    def clear_memory(self, user_id: int) -> None:
        """Clear memory for a specific user."""
        if user_id in self._memories:
            del self._memories[user_id]
    
    def clear_all_memories(self) -> None:
        """Clear all user memories."""
        self._memories.clear()
    
    def get_memory_variables(self, user_id: int) -> Dict[str, str]:
        """Get memory variables for a user."""
        memory = self.get_memory(user_id)
        return memory.load_memory_variables({})
    
    def save_context(self, user_id: int, inputs: Dict[str, str], outputs: Dict[str, str]) -> None:
        """Save context to user's memory."""
        memory = self.get_memory(user_id)
        memory.save_context(inputs, outputs)
    
    def get_user_count(self) -> int:
        """Get the number of users with active memories."""
        return len(self._memories)
    
    def get_user_ids(self) -> list:
        """Get list of user IDs with active memories."""
        return list(self._memories.keys())


# Global memory manager instance
memory_manager = MemoryManager()
