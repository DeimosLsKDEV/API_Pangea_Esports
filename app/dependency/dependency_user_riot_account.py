from fastapi import Depends
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.cruds import crud_user_riot_account


async def get_user_riot_account_repository(db: AsyncSession = Depends(get_db)) -> crud_user_riot_account.UserRiotAccountRepository:
    """Dependency to get the user riot account repository"""
    return crud_user_riot_account.UserRiotAccountRepository(db=db)
