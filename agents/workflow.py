"""
LangGraph Workflow for 3-Agent System
This is a convenience wrapper that imports from the modular agent files.

For the actual implementation, see:
- agents/agent1_query_planner.py
- agents/agent2_data_retrieval.py
- agents/agent3_synthesis.py
- agents/orchestrator.py
"""

# Import everything from orchestrator for backward compatibility
from agents.orchestrator import create_workflow, run_query
from agents.state import AgentState
from agents.agent1_query_planner import QueryPlannerAgent
from agents.agent2_data_retrieval import DataRetrievalAgent
from agents.agent3_synthesis import SynthesisAgent

__all__ = [
    'create_workflow',
    'run_query',
    'AgentState',
    'QueryPlannerAgent',
    'DataRetrievalAgent',
    'SynthesisAgent'
]
