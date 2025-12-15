"""
Session Memory: In-memory storage for learned mappings during a chat session.
Separate from persistent metadata.
"""
from typing import Dict, Optional
from collections import defaultdict

class SessionMemory:
    """
    Stores learned value mappings for the current session.
    Format: {resource_id: {filter_name: {user_input: working_value}}}
    """
    
    def __init__(self):
        self.mappings: Dict[str, Dict[str, Dict[str, str]]] = defaultdict(
            lambda: defaultdict(dict)
        )
        self.query_history: list = []
    
    def add_mapping(
        self,
        resource_id: str,
        filter_name: str,
        user_input: str,
        working_value: str
    ):
        """
        Store a successful mapping.
        
        Args:
            resource_id: API resource ID
            filter_name: Filter name (e.g., "state", "crop")
            user_input: User's input value (e.g., "maharashtra")
            working_value: API's accepted value (e.g., "Maharashtra")
        """
        self.mappings[resource_id][filter_name][user_input.lower()] = working_value
    
    def get_mapping(
        self,
        resource_id: str,
        filter_name: str,
        user_input: str
    ) -> Optional[str]:
        """
        Retrieve a learned mapping.
        
        Returns:
            The working value if found, None otherwise
        """
        return self.mappings.get(resource_id, {}).get(filter_name, {}).get(user_input.lower())
    
    def has_mapping(
        self,
        resource_id: str,
        filter_name: str,
        user_input: str
    ) -> bool:
        """Check if a mapping exists."""
        return self.get_mapping(resource_id, filter_name, user_input) is not None
    
    def add_query(self, query: str, response: str):
        """Store query-response pair for context."""
        self.query_history.append({
            "query": query,
            "response": response
        })
    
    def get_recent_queries(self, n: int = 5) -> list:
        """Get last N queries."""
        return self.query_history[-n:]
    
    def clear(self):
        """Clear all session data."""
        self.mappings.clear()
        self.query_history.clear()
    
    def get_all_mappings(self) -> dict:
        """Get all mappings for debugging."""
        return dict(self.mappings)
