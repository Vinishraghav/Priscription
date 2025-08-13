import time
from datetime import datetime

# Global application state
app_state = {
    "start_time": time.time(),
    "total_requests": 0,
    "successful_extractions": 0,
    "failed_extractions": 0,
    "last_processed_file": None,
    "processing_history": [],
    "active_sessions": set()
}
