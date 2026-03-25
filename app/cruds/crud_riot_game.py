from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from app.models.models_riot import RiotGameDetails
from app.schemas import schemas_riot_game


class RiotGameDetailsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_match_id(self, match_id: str) -> Optional[schemas_riot_game.RiotGameDetails]:
        result = await self.db.execute(
            select(RiotGameDetails).where(RiotGameDetails.match_id == match_id)
        )
        row = result.scalars().first()
        return schemas_riot_game.RiotGameDetails.model_validate(row) if row else None

    async def exists(self, match_id: str) -> bool:
        result = await self.db.execute(
            select(RiotGameDetails.id).where(RiotGameDetails.match_id == match_id)
        )
        return result.scalars().first() is not None

    async def create(self, match_id: str, data: dict, user_id: int) -> schemas_riot_game.RiotGameDetails:
        record = RiotGameDetails(match_id=match_id, data=data, user_id=user_id)
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return schemas_riot_game.RiotGameDetails.model_validate(record)

    async def get_existing_match_ids(self, match_ids: List[str], user_id: int) -> set[str]:
        result = await self.db.execute(
            select(RiotGameDetails.match_id).where(
                RiotGameDetails.match_id.in_(match_ids),
                RiotGameDetails.user_id == user_id
            )
        )
        return set(result.scalars().all())

    async def get_all_by_match_ids(self, match_ids: List[str]) -> List[schemas_riot_game.RiotGameDetails]:
        result = await self.db.execute(
            select(RiotGameDetails).where(RiotGameDetails.match_id.in_(match_ids))
        )
        rows = result.scalars().all()
        return [schemas_riot_game.RiotGameDetails.model_validate(r) for r in rows]

    async def get_recent_by_user_id(
        self, user_id: int, limit: int = 30
    ) -> List[schemas_riot_game.RiotGameDetails]:
        result = await self.db.execute(
            select(RiotGameDetails)
            .where(RiotGameDetails.user_id == user_id)
            .order_by(RiotGameDetails.created_at.desc())
            .limit(limit)
        )
        rows = result.scalars().all()
        return [schemas_riot_game.RiotGameDetails.model_validate(r) for r in rows]
