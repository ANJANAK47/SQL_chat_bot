"""
Chat Memory.
Manages conversation history for context-aware responses.
"""

# ============================================
# IMPORTS
# ============================================
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import os


# ============================================
# CHAT MEMORY CLASS
# ============================================
class ChatMemory:
    """
    Manages conversation history for a chat session.
    """
    
    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        self.messages: List[Dict[str, Any]] = []
        self.session_id: str = datetime.now().strftime("%Y%m%d_%H%M%S")

    def add_message(self, role: str, content: str, metadata: Dict = None) -> None:
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        self.messages.append(message)

        if len(self.messages) > self.max_history:
            self.messages = self.messages[-self.max_history:]

    def get_history(self) -> List[Dict[str, str]]:
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in self.messages
        ]

    def get_context_string(self) -> str:
        if not self.messages:
            return "No previous conversations"
        
        context = "Previous conversation:\n"
        for msg in self.messages[-5:]:
            if msg["role"] == "user":
                role = "User"
            else:
                role = "Assistant"
            context += f"{role}: {msg['content'][:200]}\n"
        return context

    def get_last_query_info(self) -> Optional[Dict[str, Any]]:
        for msg in reversed(self.messages):
            if msg["role"] == "assistant" and msg.get("metadata"):
                return msg["metadata"]
        return None

    def clear(self) -> None:
        self.messages = []

    def get_message_count(self) -> int:
        return len(self.messages)

    def save_to_file(self, filepath: str = None) -> str:
        if filepath is None:
            os.makedirs("data/conversations", exist_ok=True)
            filepath = f"data/conversations/chat_{self.session_id}.json"

        with open(filepath, 'w') as f:
            json.dump({
                "session_id": self.session_id,
                "messages": self.messages
            }, f, indent=2)
        return filepath
    
    def load_from_file(self, filepath: str) -> bool:
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
                self.session_id = data.get("session_id", self.session_id)
                self.messages = data.get("messages", [])
            return True
        except Exception as e:
            print(f"Error loading chat history: {e}")
            return False


# ============================================
# SINGLETON INSTANCE
# ============================================
_chat_memory_instance = None

def get_chat_memory() -> ChatMemory:
    """
    Get the chat memory instance (singleton).
    """
    global _chat_memory_instance
    if _chat_memory_instance is None:
        _chat_memory_instance = ChatMemory()
    return _chat_memory_instance

def reset_chat_memory() -> ChatMemory:
    """
    Reset and get a fresh chat memory instance.
    """
    global _chat_memory_instance
    _chat_memory_instance = ChatMemory()
    return _chat_memory_instance


# ============================================
# TEST
# ============================================
if __name__ == "__main__":
    print("Testing Chat Memory...\n")
    
    # Create memory instance
    memory = get_chat_memory()
    
    # Test adding messages
    print("=" * 50)
    print("Test 1: Adding Messages")
    print("=" * 50)
    
    memory.add_message("user", "Which students are failing?")
    memory.add_message(
        "assistant", 
        "Found 5 students with failing grades.",
        metadata={"sql_query": "SELECT * FROM students...", "anomalies": ["John", "Jane"]}
    )
    memory.add_message("user", "Why them?")
    memory.add_message("assistant", "These students have low attendance and poor exam scores.")
    
    print(f"Message count: {memory.get_message_count()}")
    
    # Test getting history
    print("\n" + "=" * 50)
    print("Test 2: Get History")
    print("=" * 50)
    history = memory.get_history()
    for h in history:
        print(f"  {h['role']}: {h['content'][:50]}...")
    
    # Test context string
    print("\n" + "=" * 50)
    print("Test 3: Context String")
    print("=" * 50)
    print(memory.get_context_string())
    
    # Test last query info
    print("\n" + "=" * 50)
    print("Test 4: Last Query Info")
    print("=" * 50)
    last_info = memory.get_last_query_info()
    print(f"Last metadata: {last_info}")
    
    # Test save to file
    print("\n" + "=" * 50)
    print("Test 5: Save to File")
    print("=" * 50)
    filepath = memory.save_to_file()
    print(f"Saved to: {filepath}")
    
    print("\nChat Memory test complete!")
