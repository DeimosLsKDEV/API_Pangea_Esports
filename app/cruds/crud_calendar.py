from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, text
from datetime import datetime, timedelta
from typing import Optional, List
from app.models.models_calendar import Meet, MeetParticipants
from app.schemas import schemas_calendar


class MeetRepository:
    """Repositorio para operaciones de reuniones"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_meet_by_id(self, meet_id: int) -> Optional[schemas_calendar.Meet]:
        result = await self.db.execute(select(Meet).where(Meet.id == meet_id))
        meet = result.scalars().first()
        return schemas_calendar.Meet.model_validate(meet) if meet else None

    async def get_meets_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> List[schemas_calendar.Meet]:
        result = await self.db.execute(
            select(Meet)
            .join(MeetParticipants, MeetParticipants.meet_id == Meet.id)
            .where(MeetParticipants.user_id == user_id)
            .offset(skip).limit(limit)
        )
        meets = result.scalars().all()
        return [schemas_calendar.Meet.model_validate(m) for m in meets]

    async def get_meets_by_user_and_date(
        self, user_id: int, date_from: datetime, date_to: datetime, limit: int = 50
    ) -> List[schemas_calendar.Meet]:
        """Busca reuniones de un usuario dentro de un rango de fechas."""
        result = await self.db.execute(
            select(Meet)
            .join(MeetParticipants, MeetParticipants.meet_id == Meet.id)
            .where(
                MeetParticipants.user_id == user_id,
                Meet.datetime >= date_from,
                Meet.datetime < date_to,
            )
            .order_by(Meet.datetime)
            .limit(limit)
        )
        meets = result.scalars().all()
        return [schemas_calendar.Meet.model_validate(m) for m in meets]

    async def get_all_meets(self, skip: int = 0, limit: int = 100) -> List[schemas_calendar.Meet]:
        result = await self.db.execute(select(Meet).offset(skip).limit(limit))
        meets = result.scalars().all()
        return [schemas_calendar.Meet.model_validate(m) for m in meets]

    async def get_overlapping_meets(
        self, user_ids: List[int], meet_datetime: datetime, duration_minutes: int
    ) -> List[dict]:
        """Busca reuniones que se solapan con el rango dado para cualquiera de los usuarios."""
        new_end = meet_datetime + timedelta(minutes=duration_minutes)
        # existing_end = meet.datetime + meet.duration_minutes minutos
        existing_end = Meet.datetime + func.make_interval(0, 0, 0, 0, 0, Meet.duration_minutes, 0)
        result = await self.db.execute(
            select(Meet, MeetParticipants.user_id)
            .join(MeetParticipants, MeetParticipants.meet_id == Meet.id)
            .where(
                MeetParticipants.user_id.in_(user_ids),
                Meet.datetime < new_end,
                existing_end > meet_datetime,
            )
        )
        rows = result.all()
        seen = set()
        conflicts = []
        for meet, user_id in rows:
            key = (meet.id, user_id)
            if key not in seen:
                seen.add(key)
                conflicts.append({"meet_id": meet.id, "summary": meet.summary, "user_id": user_id})
        return conflicts

    async def create_meet(self, meet_datetime: datetime, meet_url: str, summary: str = "Reunión Pangea Esports", duration_minutes: int = 60, google_event_id: Optional[str] = None) -> schemas_calendar.Meet:
        new_meet = Meet(datetime=meet_datetime, meet_url=meet_url, summary=summary, duration_minutes=duration_minutes, google_event_id=google_event_id)
        self.db.add(new_meet)
        await self.db.commit()
        await self.db.refresh(new_meet)
        return schemas_calendar.Meet.model_validate(new_meet)

    async def update_meet(self, meet_id: int, meet_datetime: Optional[datetime] = None) -> Optional[schemas_calendar.Meet]:
        result = await self.db.execute(select(Meet).where(Meet.id == meet_id))
        meet = result.scalars().first()
        if not meet:
            return None

        if meet_datetime is not None:
            meet.datetime = meet_datetime

        await self.db.commit()
        await self.db.refresh(meet)
        return schemas_calendar.Meet.model_validate(meet)

    async def delete_meet(self, meet_id: int) -> bool:
        result = await self.db.execute(select(Meet).where(Meet.id == meet_id))
        meet = result.scalars().first()
        if not meet:
            return False
        await self.db.delete(meet)
        await self.db.commit()
        return True


class MeetParticipantRepository:
    """Repositorio para operaciones de participantes de reuniones"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_participants_by_meet_id(self, meet_id: int) -> List[schemas_calendar.MeetParticipant]:
        result = await self.db.execute(
            select(MeetParticipants).where(MeetParticipants.meet_id == meet_id)
        )
        participants = result.scalars().all()
        return [schemas_calendar.MeetParticipant.model_validate(p) for p in participants]

    async def get_participant_by_id(self, participant_id: int) -> Optional[schemas_calendar.MeetParticipant]:
        result = await self.db.execute(
            select(MeetParticipants).where(MeetParticipants.id == participant_id)
        )
        participant = result.scalars().first()
        return schemas_calendar.MeetParticipant.model_validate(participant) if participant else None

    async def get_participant_by_meet_and_user(self, meet_id: int, user_id: int) -> Optional[schemas_calendar.MeetParticipant]:
        result = await self.db.execute(
            select(MeetParticipants).where(
                MeetParticipants.meet_id == meet_id,
                MeetParticipants.user_id == user_id
            )
        )
        participant = result.scalars().first()
        return schemas_calendar.MeetParticipant.model_validate(participant) if participant else None

    async def add_participant(self, meet_id: int, user_id: int) -> schemas_calendar.MeetParticipant:
        new_participant = MeetParticipants(meet_id=meet_id, user_id=user_id)
        self.db.add(new_participant)
        await self.db.commit()
        await self.db.refresh(new_participant)
        return schemas_calendar.MeetParticipant.model_validate(new_participant)

    async def update_participant(self, participant_id: int, assisted: Optional[bool] = None) -> Optional[schemas_calendar.MeetParticipant]:
        result = await self.db.execute(
            select(MeetParticipants).where(MeetParticipants.id == participant_id)
        )
        participant = result.scalars().first()
        if not participant:
            return None

        if assisted is not None:
            participant.assisted = assisted

        await self.db.commit()
        await self.db.refresh(participant)
        return schemas_calendar.MeetParticipant.model_validate(participant)

    async def delete_participant(self, participant_id: int) -> bool:
        result = await self.db.execute(
            select(MeetParticipants).where(MeetParticipants.id == participant_id)
        )
        participant = result.scalars().first()
        if not participant:
            return False
        await self.db.delete(participant)
        await self.db.commit()
        return True

    async def delete_participants_by_meet_id(self, meet_id: int) -> None:
        result = await self.db.execute(
            select(MeetParticipants).where(MeetParticipants.meet_id == meet_id)
        )
        participants = result.scalars().all()
        for p in participants:
            await self.db.delete(p)
        await self.db.commit()

    async def get_meets_by_participant_user_id(self, user_id: int) -> List[schemas_calendar.MeetParticipant]:
        result = await self.db.execute(
            select(MeetParticipants).where(MeetParticipants.user_id == user_id)
        )
        participants = result.scalars().all()
        return [schemas_calendar.MeetParticipant.model_validate(p) for p in participants]
