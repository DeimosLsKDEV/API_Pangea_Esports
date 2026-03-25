from sqlalchemy import BigInteger, String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship, mapped_column, Mapped
from typing import List, Optional
from app.database import Base
from sqlalchemy.sql import func


class RiotAnalysis(Base):
    __tablename__ = "riot_analysis"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    riot_id: Mapped[str] = mapped_column(String, index=True, nullable=False)
    gamertag: Mapped[str] = mapped_column(String, nullable=False)
    total_matches_reviewed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    analyzed_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), nullable=False)

    role_analyses: Mapped[List["RiotAnalysisRole"]] = relationship(back_populates="analysis", cascade="all, delete-orphan")


class RiotAnalysisRole(Base):
    __tablename__ = "riot_analysis_role"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("riot_analysis.id", ondelete="CASCADE"), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    matches_analyzed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    strengths: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)
    improvements: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), nullable=False)

    analysis: Mapped["RiotAnalysis"] = relationship(back_populates="role_analyses")


class RiotAnalysisReview(Base):
    __tablename__ = "riot_analysis_review"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    riot_id: Mapped[str] = mapped_column(String, index=True, nullable=False)
    last_analysis_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), nullable=False)
