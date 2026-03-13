from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import Optional, List

from app.models.models_agent import AgentConversation, AgentMessage
from app.schemas import schemas_agent


class AgentConversationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_conversation(
        self, user_id: int, title: Optional[str] = None
    ) -> schemas_agent.Conversation:
        conversation = AgentConversation(user_id=user_id, title=title)
        self.db.add(conversation)
        await self.db.commit()
        await self.db.refresh(conversation)
        return schemas_agent.Conversation.model_validate(conversation)

    async def get_conversation_by_id(
        self, conversation_id: int
    ) -> Optional[schemas_agent.Conversation]:
        result = await self.db.execute(
            select(AgentConversation).where(AgentConversation.id == conversation_id)
        )
        conversation = result.scalars().first()
        return schemas_agent.Conversation.model_validate(conversation) if conversation else None

    async def get_conversation_with_messages(
        self, conversation_id: int
    ) -> Optional[schemas_agent.ConversationWithMessages]:
        result = await self.db.execute(
            select(AgentConversation)
            .options(selectinload(AgentConversation.messages))
            .where(AgentConversation.id == conversation_id)
        )
        conversation = result.scalars().first()
        if not conversation:
            return None
        return schemas_agent.ConversationWithMessages.model_validate(conversation)

    async def get_active_conversation_by_user(
        self, user_id: int
    ) -> Optional[schemas_agent.Conversation]:
        """Obtiene la conversación activa (más reciente) del usuario"""
        result = await self.db.execute(
            select(AgentConversation)
            .where(AgentConversation.user_id == user_id)
            .order_by(AgentConversation.created_at.desc())
            .limit(1)
        )
        conversation = result.scalars().first()
        return schemas_agent.Conversation.model_validate(conversation) if conversation else None

    async def get_conversations_by_user_id(
        self, user_id: int, skip: int = 0, limit: int = 50
    ) -> List[schemas_agent.Conversation]:
        result = await self.db.execute(
            select(AgentConversation)
            .where(AgentConversation.user_id == user_id)
            .order_by(AgentConversation.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        conversations = result.scalars().all()
        return [schemas_agent.Conversation.model_validate(c) for c in conversations]

    async def delete_conversation(self, conversation_id: int) -> bool:
        result = await self.db.execute(
            select(AgentConversation).where(AgentConversation.id == conversation_id)
        )
        conversation = result.scalars().first()
        if not conversation:
            return False
        await self.db.delete(conversation)
        await self.db.commit()
        return True

    async def update_conversation_title(
        self, conversation_id: int, title: str
    ) -> Optional[schemas_agent.Conversation]:
        result = await self.db.execute(
            select(AgentConversation).where(AgentConversation.id == conversation_id)
        )
        conversation = result.scalars().first()
        if not conversation:
            return None
        conversation.title = title
        await self.db.commit()
        await self.db.refresh(conversation)
        return schemas_agent.Conversation.model_validate(conversation)


class AgentMessageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_message(
        self, conversation_id: int, role: str, content: str
    ) -> schemas_agent.Message:
        message = AgentMessage(
            conversation_id=conversation_id,
            role=role,
            content=content
        )
        self.db.add(message)
        await self.db.commit()
        await self.db.refresh(message)
        return schemas_agent.Message.model_validate(message)

    async def get_messages_by_conversation_id(
        self, conversation_id: int
    ) -> List[schemas_agent.Message]:
        result = await self.db.execute(
            select(AgentMessage)
            .where(AgentMessage.conversation_id == conversation_id)
            .order_by(AgentMessage.created_at.asc())
        )
        messages = result.scalars().all()
        return [schemas_agent.Message.model_validate(m) for m in messages]
