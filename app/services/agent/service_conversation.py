from typing import List

from app.cruds import crud_agent
from app.exceptions import exceptions_utils
from app.schemas import schemas_agent


async def get_conversations(
    user_id: int,
    skip: int,
    limit: int,
    conversation_repo: crud_agent.AgentConversationRepository,
) -> List[schemas_agent.Conversation]:
    return await conversation_repo.get_conversations_by_user_id(
        user_id=user_id, skip=skip, limit=limit
    )


async def get_conversation_detail(
    user_id: int,
    conversation_id: int,
    conversation_repo: crud_agent.AgentConversationRepository,
) -> schemas_agent.ConversationWithMessages:
    conversation = await conversation_repo.get_conversation_with_messages(conversation_id)
    if not conversation:
        raise exceptions_utils.NotFoundException(
            detail=f"Conversación con ID {conversation_id} no encontrada"
        )
    if conversation.user_id != user_id:
        raise exceptions_utils.ForbiddenException(
            detail="No tienes permisos para acceder a esta conversación"
        )
    return conversation


async def delete_conversation(
    user_id: int,
    conversation_id: int,
    conversation_repo: crud_agent.AgentConversationRepository,
) -> None:
    conversation = await conversation_repo.get_conversation_by_id(conversation_id)
    if not conversation:
        raise exceptions_utils.NotFoundException(
            detail=f"Conversación con ID {conversation_id} no encontrada"
        )
    if conversation.user_id != user_id:
        raise exceptions_utils.ForbiddenException(
            detail="No tienes permisos para eliminar esta conversación"
        )
    await conversation_repo.delete_conversation(conversation_id)
