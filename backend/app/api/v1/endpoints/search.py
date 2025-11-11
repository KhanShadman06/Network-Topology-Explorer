from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.session import get_db

router = APIRouter()

@router.get("/")
async def search(
    q: str = Query(..., min_length=1),
    type: str = Query(None),
    db: Session = Depends(get_db)
):
    """Global search across devices, interfaces, and connections"""
    return {"results": []}
