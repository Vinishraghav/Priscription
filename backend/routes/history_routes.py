from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from utils.history import get_history, init_db

router = APIRouter(prefix="/history", tags=["history"])

# Ensure DB is initialized when module loads
init_db()

@router.get("/")
async def list_history(
    q: Optional[str] = Query(default=None, description="Search in filename or raw text"),
    limit: int = Query(default=50, ge=1, le=200)
):
    try:
        records = get_history(limit=limit, search=q)
        return {"count": len(records), "items": records}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
