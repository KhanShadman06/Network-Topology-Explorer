from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db

router = APIRouter()

@router.get("/")
async def list_users(db: Session = Depends(get_db)):
    """List all users"""
    return {"users": []}

@router.post("/")
async def create_user(db: Session = Depends(get_db)):
    """Create new user"""
    return {"user": {}}
