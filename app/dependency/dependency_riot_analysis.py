from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db
from app.cruds import crud_riot_analysis


async def get_riot_analysis_repository(
    db: AsyncSession = Depends(get_db),
) -> crud_riot_analysis.RiotAnalysisRepository:
    return crud_riot_analysis.RiotAnalysisRepository(db=db)
