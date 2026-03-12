from sqlalchemy import MetaData, Column, BigInteger, Integer, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship, mapped_column, Mapped
from typing import List
from app.database import Base
from sqlalchemy.sql import func

meta = MetaData()

class Meet(Base):
    __tablename__ = "meet"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    summary: Mapped[str] = mapped_column(String, nullable=False, default="Reunión Pangea Esports")
    datetime: Mapped[DateTime] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    meet_url: Mapped[str] = mapped_column(String)
    google_event_id: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),server_default=func.current_timestamp(),nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),onupdate=func.current_timestamp(),server_onupdate=func.current_timestamp(),nullable=True)

    participants: Mapped[List["MeetParticipants"]] = relationship(back_populates="meet", cascade="all, delete-orphan")

class MeetParticipants(Base):
    __tablename__ = "meet_participant"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    meet_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("meet.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    assisted: Mapped[bool] = mapped_column(nullable=True, default=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),server_default=func.current_timestamp(),nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),onupdate=func.current_timestamp(),server_onupdate=func.current_timestamp(),nullable=True)

    meet: Mapped["Meet"] = relationship(back_populates="participants")
    user: Mapped["User"] = relationship(back_populates="meet_participants")