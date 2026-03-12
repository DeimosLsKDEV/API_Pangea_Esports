from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db
from app.cruds import crud_agent


async def get_conversation_repository(
    db: AsyncSession = Depends(get_db),
) -> crud_agent.AgentConversationRepository:
    return crud_agent.AgentConversationRepository(db=db)


async def get_message_repository(
    db: AsyncSession = Depends(get_db),
) -> crud_agent.AgentMessageRepository:
    return crud_agent.AgentMessageRepository(db=db)
