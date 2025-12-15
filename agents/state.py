"""
State definition for the LangGraph workflow.
"""
from typing import TypedDict, List, Dict


class AgentState(TypedDict):
    """State passed between agents in the workflow."""
    # Input
    query: str
    session_memory: object  # SessionMemory instance
    
    # Agent 1 outputs
    decomposed: Dict
    execution_plan: Dict
    selected_apis: List[Dict]
    
    # Agent 2 outputs
    retrieved_data: List[Dict]
    successful_apis: List[str]
    learned_mappings: List[Dict]
    aggregated_data: Dict  # Pre-aggregated data for Agent 3
    
    # Agent 3 outputs
    final_response: str
    citations: List[Dict]
    analysis_results: Dict  # Analysis results from Agent 3
    
    # Metadata
    errors: List[str]
    step: str
