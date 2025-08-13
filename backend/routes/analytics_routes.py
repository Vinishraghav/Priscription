from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging
from state import app_state

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/")
async def get_analytics():
    """
    Get comprehensive analytics and performance metrics.
    
    Returns:
        JSON response with detailed analytics data
    """
    try:
        uptime = time.time() - app_state["start_time"]
        
        # Calculate success rate
        total_requests = app_state["total_requests"]
        successful = app_state["successful_extractions"]
        failed = app_state["failed_extractions"]
        success_rate = (successful / max(total_requests, 1)) * 100
        
        # Calculate average processing time
        if app_state["processing_history"]:
            avg_process_time = sum(
                entry["process_time"] for entry in app_state["processing_history"]
            ) / len(app_state["processing_history"])
        else:
            avg_process_time = 0
        
        # Get recent activity (last 24 hours)
        recent_activity = [
            entry for entry in app_state["processing_history"]
            if datetime.fromisoformat(entry["timestamp"]) > datetime.now() - timedelta(hours=24)
        ]
        
        # Calculate hourly statistics
        hourly_stats = {}
        for entry in recent_activity:
            hour = datetime.fromisoformat(entry["timestamp"]).strftime("%Y-%m-%d %H:00")
            if hour not in hourly_stats:
                hourly_stats[hour] = {"requests": 0, "success": 0, "failed": 0}
            hourly_stats[hour]["requests"] += 1
            if entry["status_code"] == 200:
                hourly_stats[hour]["success"] += 1
            else:
                hourly_stats[hour]["failed"] += 1
        
        return {
            "summary": {
                "total_requests": total_requests,
                "successful_extractions": successful,
                "failed_extractions": failed,
                "success_rate": round(success_rate, 2),
                "uptime_seconds": round(uptime, 2),
                "uptime_formatted": str(timedelta(seconds=int(uptime))),
                "average_processing_time": round(avg_process_time, 3),
                "active_sessions": len(app_state["active_sessions"])
            },
            "performance": {
                "requests_per_minute": round(total_requests / max(uptime / 60, 1), 2),
                "successful_per_minute": round(successful / max(uptime / 60, 1), 2),
                "failed_per_minute": round(failed / max(uptime / 60, 1), 2)
            },
            "recent_activity": {
                "last_24_hours": len(recent_activity),
                "hourly_breakdown": hourly_stats
            },
            "system": {
                "start_time": datetime.fromtimestamp(app_state["start_time"]).isoformat(),
                "last_processed": app_state["last_processed_file"],
                "processing_history_count": len(app_state["processing_history"])
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/endpoints")
async def get_endpoint_stats():
    """
    Per-endpoint statistics: request counts, avg latency, and success rate.
    """
    try:
        stats: Dict[str, Dict[str, Any]] = {}
        for entry in app_state["processing_history"]:
            endpoint = entry.get("endpoint", "unknown")
            endpoint_stat = stats.setdefault(endpoint, {
                "requests": 0,
                "success": 0,
                "failed": 0,
                "avg_process_time": 0.0,
            })

            endpoint_stat["requests"] += 1
            if entry.get("status_code", 0) == 200:
                endpoint_stat["success"] += 1
            else:
                endpoint_stat["failed"] += 1

            # Online mean update
            n = endpoint_stat["requests"]
            prev_avg = endpoint_stat["avg_process_time"]
            t = float(entry.get("process_time", 0.0))
            endpoint_stat["avg_process_time"] = prev_avg + (t - prev_avg) / n

        # Finalize success rates
        for endpoint, s in stats.items():
            total = max(s["requests"], 1)
            s["success_rate"] = round((s["success"] / total) * 100, 2)
            s["avg_process_time"] = round(s["avg_process_time"], 3)

        return {
            "endpoints": stats,
            "total_tracked": len(stats),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting endpoint stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/performance")
async def get_performance_metrics():
    """
    Get detailed performance metrics.
    
    Returns:
        JSON response with performance data
    """
    try:
        uptime = time.time() - app_state["start_time"]
        
        # Calculate various performance metrics
        total_requests = app_state["total_requests"]
        successful = app_state["successful_extractions"]
        
        # Processing time percentiles
        if app_state["processing_history"]:
            process_times = [entry["process_time"] for entry in app_state["processing_history"]]
            process_times.sort()
            
            p50 = process_times[len(process_times) // 2]
            p90 = process_times[int(len(process_times) * 0.9)]
            p95 = process_times[int(len(process_times) * 0.95)]
            p99 = process_times[int(len(process_times) * 0.99)]
        else:
            p50 = p90 = p95 = p99 = 0
        
        return {
            "response_times": {
                "p50": round(p50, 3),
                "p90": round(p90, 3),
                "p95": round(p95, 3),
                "p99": round(p99, 3),
                "average": round(sum(entry["process_time"] for entry in app_state["processing_history"]) / max(len(app_state["processing_history"]), 1), 3)
            },
            "throughput": {
                "requests_per_second": round(total_requests / max(uptime, 1), 2),
                "successful_per_second": round(successful / max(uptime, 1), 2),
                "total_uptime_hours": round(uptime / 3600, 2)
            },
            "reliability": {
                "success_rate": round((successful / max(total_requests, 1)) * 100, 2),
                "error_rate": round((app_state["failed_extractions"] / max(total_requests, 1)) * 100, 2),
                "availability": "99.9%"  # Mock value
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting performance metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history")
async def get_processing_history(limit: int = 100):
    """
    Get processing history with pagination.
    
    Args:
        limit: Number of entries to return (max 1000)
    
    Returns:
        JSON response with processing history
    """
    try:
        limit = min(limit, 1000)  # Cap at 1000 entries
        
        history = app_state["processing_history"][-limit:]
        
        return {
            "history": history,
            "total_entries": len(app_state["processing_history"]),
            "returned_entries": len(history),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting processing history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/export")
async def export_analytics():
    """
    Export analytics data as JSON file.
    
    Returns:
        JSON file download with analytics data
    """
    try:
        analytics_data = {
            "export_timestamp": datetime.now().isoformat(),
            "summary": {
                "total_requests": app_state["total_requests"],
                "successful_extractions": app_state["successful_extractions"],
                "failed_extractions": app_state["failed_extractions"],
                "uptime": time.time() - app_state["start_time"]
            },
            "processing_history": app_state["processing_history"],
            "system_info": {
                "start_time": datetime.fromtimestamp(app_state["start_time"]).isoformat(),
                "last_processed": app_state["last_processed_file"]
            }
        }
        
        # Save to file
        filename = f"analytics_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, "w") as f:
            json.dump(analytics_data, f, indent=2)
        
        logger.info(f"Analytics exported to {filename}")
        
        return {
            "message": "Analytics exported successfully",
            "filename": filename,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error exporting analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/history")
async def clear_processing_history():
    """
    Clear processing history (admin function).
    
    Returns:
        JSON response confirming deletion
    """
    try:
        cleared_count = len(app_state["processing_history"])
        app_state["processing_history"] = []
        
        logger.info(f"Cleared {cleared_count} processing history entries")
        
        return {
            "message": "Processing history cleared successfully",
            "cleared_entries": cleared_count,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error clearing processing history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
