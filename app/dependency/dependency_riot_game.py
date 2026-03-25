from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db
from app.cruds import crud_riot_game


async def get_riot_game_details_repository(
    db: AsyncSession = Depends(get_db),
) -> crud_riot_game.RiotGameDetailsRepository:
    return crud_riot_game.RiotGameDetailsRepository(db=db)
