from sqlalchemy import Column, BigInteger, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship, mapped_column, Mapped
from typing import List
from app.database import Base
from sqlalchemy.sql import func


class AgentConversation(Base):
    __tablename__ = "agent_conversations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=True)
    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at = mapped_column(
        DateTime(timezone=True),
        onupdate=func.current_timestamp(),
        server_onupdate=func.current_timestamp(),
        nullable=True
    )

    # Relationships
    user = relationship("User", back_populates="agent_conversations")
    messages: Mapped[List["AgentMessage"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AgentMessage.created_at"
    )


class AgentMessage(Base):
    __tablename__ = "agent_messages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    conversation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("agent_conversations.id", ondelete="CASCADE"),
        index=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # "user", "assistant", "system"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )

    # Relationships
    conversation: Mapped["AgentConversation"] = relationship(back_populates="messages")
