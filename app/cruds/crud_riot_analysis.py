from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional, List
from datetime import datetime, timezone

from app.models.models_riot_analysis import RiotAnalysis, RiotAnalysisRole, RiotAnalysisReview
from app.schemas import schemas_riot_analysis


class RiotAnalysisRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def save_analysis(
        self,
        user_id: int,
        response: schemas_riot_analysis.RiotAnalysisResponse,
    ) -> RiotAnalysis:
        """Guarda un análisis completo con sus roles en la BD."""
        analysis = RiotAnalysis(
            user_id=user_id,
            riot_id=response.puuid,
            gamertag=response.gamertag,
            total_matches_reviewed=response.total_matches_reviewed,
            detail=response.detail,
        )
        self.db.add(analysis)
        await self.db.flush()

        for role_analysis in response.analyses:
            role_record = RiotAnalysisRole(
                analysis_id=analysis.id,
                role=role_analysis.role,
                matches_analyzed=role_analysis.matches_analyzed,
                strengths=[s.model_dump() for s in role_analysis.strengths],
                improvements=[i.model_dump() for i in role_analysis.improvements],
                summary=role_analysis.summary,
            )
            self.db.add(role_record)

        await self.db.commit()
        await self.db.refresh(analysis)
        return analysis

    async def upsert_review(self, user_id: int, riot_id: str) -> RiotAnalysisReview:
        """Crea o actualiza el registro de revisión con la fecha actual en UTC."""
        result = await self.db.execute(
            select(RiotAnalysisReview).where(
                RiotAnalysisReview.user_id == user_id,
                RiotAnalysisReview.riot_id == riot_id,
            )
        )
        review = result.scalars().first()

        now_utc = datetime.now(timezone.utc)
        if review:
            review.last_analysis_at = now_utc
        else:
            review = RiotAnalysisReview(
                user_id=user_id,
                riot_id=riot_id,
                last_analysis_at=now_utc,
            )
            self.db.add(review)

        await self.db.commit()
        await self.db.refresh(review)
        return review

    async def get_review(self, user_id: int, riot_id: str) -> Optional[RiotAnalysisReview]:
        """Obtiene el registro de revisión para un usuario y riot_id."""
        result = await self.db.execute(
            select(RiotAnalysisReview).where(
                RiotAnalysisReview.user_id == user_id,
                RiotAnalysisReview.riot_id == riot_id,
            )
        )
        return result.scalars().first()

    async def get_last_analysis(self, user_id: int, riot_id: str) -> Optional[RiotAnalysis]:
        """Obtiene el último análisis guardado para un usuario y riot_id."""
        result = await self.db.execute(
            select(RiotAnalysis)
            .where(
                RiotAnalysis.user_id == user_id,
                RiotAnalysis.riot_id == riot_id,
            )
            .order_by(RiotAnalysis.analyzed_at.desc())
            .limit(1)
            .options(selectinload(RiotAnalysis.role_analyses))
        )
        return result.scalars().first()

    async def get_all_analyses_by_user(self, user_id: int) -> List[RiotAnalysis]:
        """Obtiene todas las revisiones de análisis del usuario, ordenadas por fecha desc."""
        result = await self.db.execute(
            select(RiotAnalysis)
            .where(RiotAnalysis.user_id == user_id)
            .order_by(RiotAnalysis.analyzed_at.desc())
            .options(selectinload(RiotAnalysis.role_analyses))
        )
        return list(result.scalars().all())
