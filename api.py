"""
FastAPI application for the Agent Workflow
Provides REST API endpoints to interact with the 3-agent system
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime
import uuid

from agents.workflow import run_query
from utils.session_memory import SessionMemory
from utils.logger import get_logger

# Initialize FastAPI app
app = FastAPI(
    title="Agent Workflow API",
    description="API for querying datasets using a 3-agent system",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Session storage (in-memory for now)
sessions: Dict[str, SessionMemory] = {}

logger = get_logger()


# Request/Response Models
class QueryRequest(BaseModel):
    """Request model for query endpoint"""
    message: str = Field(..., description="User's natural language query")
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")


class APISource(BaseModel):
    """API source details"""
    resource_id: str
    title: str
    description: Optional[str] = None
    url: str
    filters_used: Dict = {}
    record_count: int = 0


class QueryResponse(BaseModel):
    """Response model for query endpoint"""
    session_id: str
    query: str
    answer: str
    api_sources: List[APISource]
    citations: List[Dict]
    learned_mappings: List[Dict] = []
    errors: List[str] = []
    timestamp: str


class SessionInfo(BaseModel):
    """Session information"""
    session_id: str
    created_at: str
    query_count: int


# Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Agent Workflow API",
        "version": "1.0.0",
        "endpoints": {
            "POST /query": "Submit a query to the agent workflow",
            "GET /session/{session_id}": "Get session information",
            "DELETE /session/{session_id}": "Delete a session",
            "GET /sessions": "List all active sessions",
            "POST /sessions/cleanup": "Clear all sessions (useful after code changes)",
            "GET /health": "Health check"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "active_sessions": len(sessions)
    }


@app.post("/query", response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    """
    Process a user query through the agent workflow
    
    Args:
        request: QueryRequest with message and optional session_id
        
    Returns:
        QueryResponse with answer and API source details
    """
    try:
        # Get or create session
        session_id = request.session_id or str(uuid.uuid4())
        
        if session_id not in sessions:
            sessions[session_id] = SessionMemory()
            logger.info(f"Created new session: {session_id}")
        
        session_memory = sessions[session_id]
        
        # Run query through workflow
        logger.info(f"Processing query for session {session_id}: {request.message}")
        result = run_query(request.message, session_memory)
        
        # Extract API sources from retrieved data (only sources with actual records)
        api_sources = []
        retrieved_data = result.get("retrieved_data", [])
        
        for data in retrieved_data:
            # Only include sources that have records
            records = data.get("records", [])
            if len(records) > 0:
                api_source = APISource(
                    resource_id=data.get("resource_id", ""),
                    title=data.get("title", "Unknown"),
                    description=data.get("description", ""),
                    url=f"https://api.data.gov.in/resource/{data.get('resource_id', '')}",
                    filters_used=data.get("filters_used", {}),
                    record_count=len(records)
                )
                api_sources.append(api_source)
        
        # Build response
        response = QueryResponse(
            session_id=session_id,
            query=request.message,
            answer=result.get("response", ""),
            api_sources=api_sources,
            citations=result.get("citations", []),
            learned_mappings=result.get("learned_mappings", []),
            errors=result.get("errors", []),
            timestamp=datetime.now().isoformat()
        )
        
        logger.info(f"Query processed successfully for session {session_id}")
        return response
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Error processing query: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@app.get("/session/{session_id}", response_model=SessionInfo)
async def get_session(session_id: str):
    """
    Get information about a session
    
    Args:
        session_id: Session identifier
        
    Returns:
        SessionInfo with session details
    """
    try:
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = sessions[session_id]
        
        # Check if session has old structure
        if not hasattr(session, 'query_history'):
            logger.warning(f"Session {session_id} has old structure, removing")
            del sessions[session_id]
            raise HTTPException(status_code=404, detail="Session has old structure and was removed")
        
        return SessionInfo(
            session_id=session_id,
            created_at=datetime.now().isoformat(),  # Would need to track this in SessionMemory
            query_count=len(session.query_history)
        )
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Error getting session info: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"Error getting session info: {str(e)}")


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """
    Delete a session
    
    Args:
        session_id: Session identifier
        
    Returns:
        Confirmation message
    """
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    del sessions[session_id]
    logger.info(f"Deleted session: {session_id}")
    
    return {"message": f"Session {session_id} deleted successfully"}


@app.post("/sessions/cleanup")
async def cleanup_sessions():
    """
    Clean up all sessions (useful after code changes)
    
    Returns:
        Confirmation message with count of removed sessions
    """
    count = len(sessions)
    sessions.clear()
    logger.info(f"Cleared all {count} sessions")
    
    return {
        "message": f"Cleared {count} sessions",
        "remaining_sessions": len(sessions)
    }


@app.get("/sessions")
async def list_sessions():
    """
    List all active sessions
    
    Returns:
        List of session IDs and their query counts
    """
    try:
        session_list = []
        sessions_to_remove = []
        
        for sid, session in sessions.items():
            try:
                # Check if session has query_history attribute
                if not hasattr(session, 'query_history'):
                    logger.warning(f"Session {sid} has old structure, marking for removal")
                    sessions_to_remove.append(sid)
                    continue
                
                session_list.append({
                    "session_id": sid,
                    "query_count": len(session.query_history)
                })
            except Exception as e:
                logger.error(f"Error processing session {sid}: {e}")
                sessions_to_remove.append(sid)
                continue
        
        # Clean up old sessions
        for sid in sessions_to_remove:
            del sessions[sid]
            logger.info(f"Removed old session: {sid}")
        
        return {
            "total_sessions": len(sessions),
            "sessions": session_list
        }
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Error listing sessions: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"Error listing sessions: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
