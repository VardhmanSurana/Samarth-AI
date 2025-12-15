"""
LangGraph Workflow Orchestrator
Coordinates the 3-agent system: Query Planner → Data Retrieval → Synthesis
"""
from langgraph.graph import StateGraph, END
from typing import Dict

from agents.state import AgentState
from agents.agent1_query_planner import QueryPlannerAgent
from agents.agent2_data_retrieval import DataRetrievalAgent
from agents.agent3_synthesis import SynthesisAgent
from utils.session_memory import SessionMemory
from utils.logger import get_logger


def create_workflow() -> StateGraph:
    """
    Create the 3-agent workflow using LangGraph.
    
    Returns:
        Compiled LangGraph workflow
    """
    # Initialize agents
    agent1 = QueryPlannerAgent()
    agent2 = DataRetrievalAgent()
    agent3 = SynthesisAgent()
    
    # Create graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("query_planner", agent1)
    workflow.add_node("data_retrieval", agent2)
    workflow.add_node("synthesis", agent3)
    
    # Add edges
    workflow.set_entry_point("query_planner")
    workflow.add_edge("query_planner", "data_retrieval")
    workflow.add_edge("data_retrieval", "synthesis")
    workflow.add_edge("synthesis", END)
    
    return workflow.compile()


def run_query(query: str, session_memory: SessionMemory = None) -> Dict:
    """
    Execute a query through the 3-agent workflow.
    
    Args:
        query: User's natural language query
        session_memory: Optional session memory (creates new if None)
        
    Returns:
        Dict with final_response, citations, and metadata
    """
    logger = get_logger()
    logger.info(f"Running query: {query}")
    
    if session_memory is None:
        session_memory = SessionMemory()
    
    # Initialize state
    initial_state: AgentState = {
        "query": query,
        "session_memory": session_memory,
        "decomposed": {},
        "execution_plan": {},
        "selected_apis": [],
        "retrieved_data": [],
        "successful_apis": [],
        "learned_mappings": [],
        "aggregated_data": {},
        "final_response": "",
        "citations": [],
        "analysis_results": {},
        "errors": [],
        "step": "initialized"
    }
    
    # Create and run workflow
    workflow = create_workflow()
    final_state = workflow.invoke(initial_state)
    
    # Store in session memory
    session_memory.add_query(query, final_state["final_response"])
    
    return {
        "query": query,
        "response": final_state["final_response"],
        "citations": final_state["citations"],
        "learned_mappings": final_state["learned_mappings"],
        "successful_apis": final_state["successful_apis"],
        "errors": final_state["errors"],
        "retrieved_data": final_state.get("retrieved_data", []),  # Include full retrieved data
        "aggregated_data": final_state.get("aggregated_data", {}),  # Include aggregated data
        "execution_plan": final_state.get("execution_plan", {}),  # Include execution plan
        "sample_records": final_state.get("sample_records", [])  # Include sample records if any
    }


# ------------------------------------------------------------------
# Test
# ------------------------------------------------------------------
if __name__ == "__main__":
    memory = SessionMemory()
    
    test_queries = [
        "What is the cotton production in Maharashtra?",
        "Compare rice prices in Kerala and Tamil Nadu"
    ]
    
    for query in test_queries:
        print("\n" + "="*80)
        print(f"Query: {query}")
        print("="*80)
        
        result = run_query(query, memory)
        
        print(f"\nResponse:\n{result['response'][:300]}...")
        print(f"\nCitations: {len(result['citations'])} sources")
        print(f"Learned: {len(result['learned_mappings'])} mappings")
