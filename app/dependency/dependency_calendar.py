from fastapi import Depends
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.cruds import crud_calendar


async def get_meet_repository(db: AsyncSession = Depends(get_db)) -> crud_calendar.MeetRepository:
    """Dependency to get the meet repository"""
    return crud_calendar.MeetRepository(db=db)


async def get_meet_participant_repository(db: AsyncSession = Depends(get_db)) -> crud_calendar.MeetParticipantRepository:
    """Dependency to get the meet participant repository"""
    return crud_calendar.MeetParticipantRepository(db=db)
