import httpx
import structlog
from typing import List, Optional, Any

from app.settings import settings
from app.schemas import schemas_agent
from app.cruds import crud_agent
from app.exceptions import exceptions_agent, exceptions_utils

logger = structlog.get_logger(__name__)

# =============================================
# Registro de herramientas MCP disponibles
# =============================================

MCP_TOOLS: List[schemas_agent.MCPTool] = [
    schemas_agent.MCPTool(
        name="get_user_info",
        description="Obtiene información del usuario actual autenticado",
        parameters=[]
    ),
    schemas_agent.MCPTool(
        name="list_meets",
        description="Lista las reuniones programadas del usuario",
        parameters=[
            schemas_agent.MCPToolParameter(
                name="limit", type="integer",
                description="Cantidad máxima de reuniones a retornar", required=False
            )
        ]
    ),
    schemas_agent.MCPTool(
        name="list_riot_accounts",
        description="Lista las cuentas de Riot Games vinculadas al usuario",
        parameters=[]
    ),
    schemas_agent.MCPTool(
        name="get_conversation_history",
        description="Obtiene el historial de una conversación del agente",
        parameters=[
            schemas_agent.MCPToolParameter(
                name="conversation_id", type="integer",
                description="ID de la conversación", required=True
            )
        ]
    ),
]

MCP_RESOURCES: List[schemas_agent.MCPResource] = [
    schemas_agent.MCPResource(
        uri="pangea://user/profile",
        name="Perfil de Usuario",
        description="Datos del perfil del usuario autenticado",
        mime_type="application/json"
    ),
    schemas_agent.MCPResource(
        uri="pangea://calendar/meets",
        name="Reuniones",
        description="Listado de reuniones del usuario",
        mime_type="application/json"
    ),
    schemas_agent.MCPResource(
        uri="pangea://riot/accounts",
        name="Cuentas Riot",
        description="Cuentas de Riot Games vinculadas al usuario",
        mime_type="application/json"
    ),
]

MCP_PROMPTS: List[schemas_agent.MCPPrompt] = [
    schemas_agent.MCPPrompt(
        name="pangea_assistant",
        description="Asistente general de Pangea Esports - ayuda con información de usuario, calendario y cuentas de juegos",
        arguments=[]
    ),
    schemas_agent.MCPPrompt(
        name="esports_coach",
        description="Coach de esports que analiza datos de juegos y da recomendaciones",
        arguments=[
            schemas_agent.MCPToolParameter(
                name="game", type="string",
                description="Nombre del juego (ej: League of Legends)", required=False
            )
        ]
    ),
]


# =============================================
# Comunicación con Ollama (Agente IA Local)
# =============================================

async def _call_ollama(
    messages: List[dict],
    model: Optional[str] = None
) -> str:
    """Envía mensajes al agente IA local (Ollama) y retorna la respuesta"""
    ollama_url = f"{settings.AGENT_OLLAMA_BASE_URL}/api/chat"
    model_name = model or settings.AGENT_OLLAMA_MODEL

    payload = {
        "model": model_name,
        "messages": messages,
        "stream": False,
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(ollama_url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "")
    except httpx.ConnectError:
        logger.error("agent_connection_failed", url=ollama_url)
        raise exceptions_agent.AgentConnectionException()
    except httpx.HTTPStatusError as e:
        logger.error("agent_http_error", status=e.response.status_code, detail=str(e))
        raise exceptions_agent.AgentProcessingException(
            detail=f"El agente IA retornó un error: {e.response.status_code}"
        )
    except Exception as e:
        logger.error("agent_unexpected_error", error=str(e))
        raise exceptions_agent.AgentProcessingException(
            detail="Error inesperado al comunicarse con el agente IA"
        )


# =============================================
# Servicio de Chat
# =============================================

async def chat(
    user_id: int,
    message: str,
    conversation_id: Optional[int],
    conversation_repo: crud_agent.AgentConversationRepository,
    message_repo: crud_agent.AgentMessageRepository,
) -> schemas_agent.ChatResponse:
    """Procesa un mensaje del usuario a través del agente IA local"""

    # Obtener o crear conversación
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
    else:
        # Crear nueva conversación con el inicio del mensaje como título
        title = message[:80] if len(message) > 80 else message
        conversation = await conversation_repo.create_conversation(
            user_id=user_id, title=title
        )

    # Guardar mensaje del usuario
    await message_repo.add_message(
        conversation_id=conversation.id,
        role="user",
        content=message
    )

    # Construir historial de mensajes para el agente
    history = await message_repo.get_messages_by_conversation_id(conversation.id)
    ollama_messages = [
        {"role": "system", "content": settings.AGENT_SYSTEM_PROMPT}
    ]
    for msg in history:
        ollama_messages.append({"role": msg.role, "content": msg.content})

    # Llamar al agente IA local
    ai_response = await _call_ollama(ollama_messages)

    # Guardar respuesta del asistente
    await message_repo.add_message(
        conversation_id=conversation.id,
        role="assistant",
        content=ai_response
    )

    return schemas_agent.ChatResponse(
        conversation_id=conversation.id,
        message=ai_response,
        role="assistant"
    )


# =============================================
# Servicios de Conversación
# =============================================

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


# =============================================
# Servicios MCP
# =============================================

def list_tools() -> schemas_agent.MCPToolListResponse:
    return schemas_agent.MCPToolListResponse(tools=MCP_TOOLS)


async def call_tool(
    tool_name: str,
    arguments: dict,
    user_id: int,
    conversation_repo: crud_agent.AgentConversationRepository,
    message_repo: crud_agent.AgentMessageRepository,
) -> schemas_agent.MCPToolCallResponse:
    """Ejecuta una herramienta MCP"""
    tool = next((t for t in MCP_TOOLS if t.name == tool_name), None)
    if not tool:
        raise exceptions_agent.MCPToolNotFoundException(
            detail=f"Herramienta MCP '{tool_name}' no encontrada"
        )

    try:
        result = await _execute_tool(tool_name, arguments, user_id, conversation_repo, message_repo)
        return schemas_agent.MCPToolCallResponse(
            tool_name=tool_name,
            success=True,
            result=result
        )
    except Exception as e:
        logger.error("mcp_tool_execution_failed", tool=tool_name, error=str(e))
        return schemas_agent.MCPToolCallResponse(
            tool_name=tool_name,
            success=False,
            error=str(e)
        )


async def _execute_tool(
    tool_name: str,
    arguments: dict,
    user_id: int,
    conversation_repo: crud_agent.AgentConversationRepository,
    message_repo: crud_agent.AgentMessageRepository,
) -> Any:
    """Ejecuta la lógica interna de una herramienta MCP"""
    if tool_name == "get_user_info":
        return {"user_id": user_id, "status": "authenticated"}

    elif tool_name == "list_meets":
        return {"message": "Funcionalidad disponible vía endpoint /calendar/meets"}

    elif tool_name == "list_riot_accounts":
        return {"message": "Funcionalidad disponible vía endpoint /users/{user_id}/riot-accounts"}

    elif tool_name == "get_conversation_history":
        conv_id = arguments.get("conversation_id")
        if not conv_id:
            raise ValueError("Se requiere conversation_id")
        conversation = await conversation_repo.get_conversation_with_messages(int(conv_id))
        if not conversation or conversation.user_id != user_id:
            raise ValueError("Conversación no encontrada o sin permisos")
        return {
            "conversation_id": conversation.id,
            "title": conversation.title,
            "messages_count": len(conversation.messages)
        }

    raise ValueError(f"Herramienta '{tool_name}' no implementada")


def list_resources() -> schemas_agent.MCPResourceListResponse:
    return schemas_agent.MCPResourceListResponse(resources=MCP_RESOURCES)


async def read_resource(
    uri: str,
    user_id: int,
) -> schemas_agent.MCPResourceReadResponse:
    """Lee un recurso MCP"""
    resource = next((r for r in MCP_RESOURCES if r.uri == uri), None)
    if not resource:
        raise exceptions_agent.MCPResourceNotFoundException(
            detail=f"Recurso MCP '{uri}' no encontrado"
        )

    content = await _read_resource_content(uri, user_id)
    return schemas_agent.MCPResourceReadResponse(
        uri=uri,
        mime_type=resource.mime_type,
        content=content
    )


async def _read_resource_content(uri: str, user_id: int) -> Any:
    """Obtiene el contenido de un recurso MCP"""
    if uri == "pangea://user/profile":
        return {"user_id": user_id, "source": "pangea_api"}
    elif uri == "pangea://calendar/meets":
        return {"message": "Consulta el endpoint /calendar/meets para datos en tiempo real"}
    elif uri == "pangea://riot/accounts":
        return {"message": "Consulta el endpoint /users/{user_id}/riot-accounts para datos en tiempo real"}
    return None


def list_prompts() -> schemas_agent.MCPPromptListResponse:
    return schemas_agent.MCPPromptListResponse(prompts=MCP_PROMPTS)


def get_prompt(
    name: str,
    arguments: dict,
) -> schemas_agent.MCPPromptGetResponse:
    """Obtiene un prompt MCP renderizado"""
    prompt = next((p for p in MCP_PROMPTS if p.name == name), None)
    if not prompt:
        raise exceptions_agent.MCPPromptNotFoundException(
            detail=f"Prompt MCP '{name}' no encontrado"
        )

    if name == "pangea_assistant":
        return schemas_agent.MCPPromptGetResponse(
            description=prompt.description,
            messages=[
                schemas_agent.MCPPromptMessage(
                    role="system",
                    content=settings.AGENT_SYSTEM_PROMPT
                )
            ]
        )
    elif name == "esports_coach":
        game = arguments.get("game", "League of Legends")
        return schemas_agent.MCPPromptGetResponse(
            description=prompt.description,
            messages=[
                schemas_agent.MCPPromptMessage(
                    role="system",
                    content=(
                        f"Eres un coach profesional de esports especializado en {game}. "
                        "Analiza datos de juegos, sugiere mejoras y da recomendaciones tácticas."
                    )
                )
            ]
        )

    return schemas_agent.MCPPromptGetResponse(
        description=prompt.description,
        messages=[]
    )
