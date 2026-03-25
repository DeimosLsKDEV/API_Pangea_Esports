from sqlalchemy import MetaData, Column, BigInteger, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship, mapped_column, Mapped
from typing import List
from app.database import Base
from sqlalchemy.sql import func

meta = MetaData()

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String, nullable=True)
    google_id: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=True)
    picture: Mapped[str] = mapped_column(String, nullable=True)
    google_refresh_token: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),server_default=func.current_timestamp(),nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),onupdate=func.current_timestamp(),server_onupdate=func.current_timestamp(),nullable=True)

    riot_accounts: Mapped[List["UserRiotAccount"]] = relationship(back_populates="user")
    meet_participants: Mapped[List["MeetParticipants"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    user_roles: Mapped[List["UserRole"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    agent_conversations: Mapped[List["AgentConversation"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class UserRiotAccount(Base):
    __tablename__ = "user_riot_account"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    riot_id: Mapped[str] = mapped_column(String, index=True)
    gamertag: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),server_default=func.current_timestamp(),nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True),onupdate=func.current_timestamp(),server_onupdate=func.current_timestamp(),nullable=True)

    user: Mapped["User"] = relationship(back_populates="riot_accounts")
    riot_account_roles: Mapped[List["RiotAccountRole"]] = relationship(back_populates="riot_account", cascade="all, delete-orphan")


class RiotPosition(Base):
    __tablename__ = "riot_position"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class RiotAccountRole(Base):
    __tablename__ = "riot_account_role"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    riot_account_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user_riot_account.id", ondelete="CASCADE"), index=True, nullable=False)
    position_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("riot_position.id", ondelete="CASCADE"), index=True, nullable=False)

    riot_account: Mapped["UserRiotAccount"] = relationship(back_populates="riot_account_roles")
    position: Mapped["RiotPosition"] = relationship()
