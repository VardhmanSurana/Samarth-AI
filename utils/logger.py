"""
Logging utility for Project Samarth.
Tracks API calls, learning events, and query performance.
"""
import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

class SamarthLogger:
    """Custom logger for tracking system events."""
    
    def __init__(self, log_dir: str = "logs", log_level: int = logging.INFO):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Setup main logger
        self.logger = logging.getLogger("Samarth")
        self.logger.setLevel(log_level)
        
        # File handler
        log_file = self.log_dir / f"samarth_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(log_level)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # Event log file (JSON)
        self.events_file = self.log_dir / f"events_{datetime.now().strftime('%Y%m%d')}.jsonl"
    
    def log_event(self, event_type: str, data: Dict[Any, Any]):
        """Log an event to JSONL file."""
        event = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "data": data
        }
        with open(self.events_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(event) + "\n")
    
    def log_query(self, query: str, execution_time: float):
        """Log a user query."""
        self.logger.info(f"Query: {query} (took {execution_time:.2f}s)")
        self.log_event("query", {
            "query": query,
            "execution_time": execution_time
        })
    
    def log_api_call(
        self,
        resource_id: str,
        filters: Dict,
        success: bool,
        records_count: int,
        variation: str = "original"
    ):
        """Log an API call."""
        self.logger.info(
            f"API Call: {resource_id} | Filters: {filters} | "
            f"Success: {success} | Records: {records_count} | Variation: {variation}"
        )
        self.log_event("api_call", {
            "resource_id": resource_id,
            "filters": filters,
            "success": success,
            "records_count": records_count,
            "variation": variation
        })
    
    def log_learning(
        self,
        resource_id: str,
        filter_name: str,
        user_input: str,
        working_value: str
    ):
        """Log a learned mapping."""
        self.logger.info(
            f"Learned: {resource_id} | {filter_name}: '{user_input}' → '{working_value}'"
        )
        self.log_event("learning", {
            "resource_id": resource_id,
            "filter_name": filter_name,
            "user_input": user_input,
            "working_value": working_value
        })
    
    def log_error(self, error_type: str, message: str, details: Dict = None):
        """Log an error."""
        self.logger.error(f"{error_type}: {message}")
        self.log_event("error", {
            "error_type": error_type,
            "message": message,
            "details": details or {}
        })
    
    def info(self, message: str):
        """Log info message."""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log warning message."""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Log error message."""
        self.logger.error(message)


# Global logger instance
_logger = None

def get_logger() -> SamarthLogger:
    """Get or create global logger instance."""
    global _logger
    if _logger is None:
        _logger = SamarthLogger()
    return _logger
