from fastapi import Depends
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.cruds import crud_user

async def get_user_repositories(db: AsyncSession = Depends(get_db)) -> crud_user.UserRepository:
    """Dependency to get the user repository"""
    return crud_user.UserRepository(db=db)