from typing import Optional

import structlog

from app.cruds import crud_agent, crud_calendar, crud_user, crud_user_riot_account
from app.exceptions import exceptions_utils
from app.schemas import schemas_agent
from app.settings import settings
from app.services.agent.llm_client import llm_client
from app.services.agent.context_providers import ContextBuilder

logger = structlog.get_logger(__name__)


async def chat(
    user_id: int,
    message: str,
    conversation_id: Optional[int],
    conversation_repo: crud_agent.AgentConversationRepository,
    message_repo: crud_agent.AgentMessageRepository,
    user_repo: crud_user.UserRepository = None,
    riot_account_repo: crud_user_riot_account.UserRiotAccountRepository = None,
    meet_repo: crud_calendar.MeetRepository = None,
) -> schemas_agent.ChatResponse:
    """Procesa un mensaje del usuario a través del agente IA local."""

    # 1. Resolver conversación
    conversation = await _resolve_conversation(
        user_id, conversation_id, conversation_repo
    )

    # 2. Persistir mensaje del usuario
    await message_repo.add_message(
        conversation_id=conversation.id, role="user", content=message
    )

    # 3. Construir historial de mensajes para el LLM (limitar a los últimos N)
    history = await message_repo.get_messages_by_conversation_id(conversation.id)
    max_history = settings.AGENT_MAX_HISTORY_MESSAGES
    if len(history) > max_history:
        history = history[-max_history:]
    ollama_messages = [{"role": "system", "content": settings.AGENT_SYSTEM_PROMPT}]

    # 4. Inyectar contexto de datos reales (extensible vía ContextBuilder)
    tool_context = await ContextBuilder.build(
        message=message,
        user_id=user_id,
        user_repo=user_repo,
        riot_account_repo=riot_account_repo,
        meet_repo=meet_repo,
    )
    if tool_context:
        ollama_messages.append(
            {
                "role": "system",
                "content": (
                    "INSTRUCCIÓN OBLIGATORIA: A continuación se muestran datos reales "
                    "obtenidos EN ESTE MOMENTO de la base de datos del usuario autenticado. "
                    "Estos datos son la ÚNICA fuente de verdad actualizada. "
                    "IGNORA cualquier dato diferente que aparezca en mensajes anteriores "
                    "de esta conversación, ya que pueden estar desactualizados. "
                    "DEBES usar EXCLUSIVAMENTE estos datos frescos para responder.\n\n"
                    + tool_context
                ),
            }
        )

    for msg in history:
        ollama_messages.append({"role": msg.role, "content": msg.content})

    # 5. Inyectar recordatorio de reglas justo antes del último mensaje del usuario
    reminder = settings.AGENT_REMINDER_PROMPT
    if reminder and len(ollama_messages) >= 2:
        # Insertar antes del último elemento (que es el mensaje user más reciente)
        ollama_messages.insert(-1, {"role": "system", "content": reminder})

    # 6. Llamar al LLM
    ai_response = await llm_client.chat(ollama_messages)

    # 6. Persistir respuesta
    await message_repo.add_message(
        conversation_id=conversation.id, role="assistant", content=ai_response
    )

    return schemas_agent.ChatResponse(
        conversation_id=conversation.id,
        message=ai_response,
        role="assistant",
    )


# =============================================
# Helpers internos
# =============================================


async def _resolve_conversation(
    user_id: int,
    conversation_id: Optional[int],
    conversation_repo: crud_agent.AgentConversationRepository,
) -> schemas_agent.Conversation:
    """Obtiene una conversación existente o crea una nueva."""
    if conversation_id:
        conversation = await conversation_repo.get_conversation_by_id(conversation_id)
        if not conversation:
            raise exceptions_utils.NotFoundException(
                detail=f"Conversación con ID {conversation_id} no encontrada"
            )
        if conversation.user_id != user_id:
            raise exceptions_utils.ForbiddenException(
                detail="No tienes permisos para acceder a esta conversación"
            )
        return conversation

    conversation = await conversation_repo.get_active_conversation_by_user(user_id)
    if not conversation:
        conversation = await conversation_repo.create_conversation(
            user_id=user_id, title="Chat IA Pangea"
        )
    return conversation
