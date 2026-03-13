from typing import Any, List

import structlog

from app.cruds import crud_agent, crud_calendar, crud_user, crud_user_riot_account
from app.exceptions import exceptions_agent
from app.schemas import schemas_agent
from app.settings import settings

# Importar tools para que se auto-registren en ToolRegistry
from app.services.agent.tools import ToolRegistry, ToolContext  # noqa: F401
from app.services.agent.tools import tool_user_info, tool_meets, tool_riot_accounts, tool_conversation  # noqa: F401
from app.services.agent.tools import tool_create_meet, tool_delete_meet, tool_update_meet  # noqa: F401
from app.services.agent.tools import tool_search_meets  # noqa: F401

logger = structlog.get_logger(__name__)


# =============================================
# Definiciones estáticas de MCP Resources / Prompts
# (Los tools se obtienen del ToolRegistry)
# =============================================

MCP_RESOURCES: List[schemas_agent.MCPResource] = [
    schemas_agent.MCPResource(
        uri="pangea://user/profile",
        name="Perfil de Usuario",
        description="Datos del perfil del usuario autenticado",
        mime_type="application/json",
    ),
    schemas_agent.MCPResource(
        uri="pangea://calendar/meets",
        name="Reuniones",
        description="Listado de reuniones del usuario",
        mime_type="application/json",
    ),
    schemas_agent.MCPResource(
        uri="pangea://riot/accounts",
        name="Cuentas Riot",
        description="Cuentas de Riot Games vinculadas al usuario",
        mime_type="application/json",
    ),
]

MCP_PROMPTS: List[schemas_agent.MCPPrompt] = [
    schemas_agent.MCPPrompt(
        name="pangea_assistant",
        description=(
            "Asistente general de Pangea Esports - ayuda con información de "
            "usuario, calendario y cuentas de juegos"
        ),
        arguments=[],
    ),
    schemas_agent.MCPPrompt(
        name="esports_coach",
        description="Coach de esports que analiza datos de juegos y da recomendaciones",
        arguments=[
            schemas_agent.MCPToolParameter(
                name="game",
                type="string",
                description="Nombre del juego (ej: League of Legends)",
                required=False,
            )
        ],
    ),
]


# =============================================
# MCP Tools
# =============================================


def list_tools() -> schemas_agent.MCPToolListResponse:
    return schemas_agent.MCPToolListResponse(tools=ToolRegistry.mcp_tool_list())


async def call_tool(
    tool_name: str,
    arguments: dict,
    user_id: int,
    conversation_repo: crud_agent.AgentConversationRepository,
    message_repo: crud_agent.AgentMessageRepository,
    user_repo: crud_user.UserRepository = None,
    riot_account_repo: crud_user_riot_account.UserRiotAccountRepository = None,
    meet_repo: crud_calendar.MeetRepository = None,
    meet_participant_repo: crud_calendar.MeetParticipantRepository = None,
) -> schemas_agent.MCPToolCallResponse:
    tool = ToolRegistry.get(tool_name)
    if not tool:
        raise exceptions_agent.MCPToolNotFoundException(
            detail=f"Herramienta MCP '{tool_name}' no encontrada"
        )

    context = ToolContext(
        user_id=user_id,
        conversation_repo=conversation_repo,
        message_repo=message_repo,
        user_repo=user_repo,
        riot_account_repo=riot_account_repo,
        meet_repo=meet_repo,
        meet_participant_repo=meet_participant_repo,
    )

    try:
        result = await tool.execute(arguments, context)
        return schemas_agent.MCPToolCallResponse(
            tool_name=tool_name, success=True, result=result
        )
    except Exception as e:
        logger.error("mcp_tool_execution_failed", tool=tool_name, error=str(e))
        return schemas_agent.MCPToolCallResponse(
            tool_name=tool_name, success=False, error=str(e)
        )


# =============================================
# MCP Resources
# =============================================


def list_resources() -> schemas_agent.MCPResourceListResponse:
    return schemas_agent.MCPResourceListResponse(resources=MCP_RESOURCES)


async def read_resource(
    uri: str,
    user_id: int,
    user_repo: crud_user.UserRepository = None,
) -> schemas_agent.MCPResourceReadResponse:
    resource = next((r for r in MCP_RESOURCES if r.uri == uri), None)
    if not resource:
        raise exceptions_agent.MCPResourceNotFoundException(
            detail=f"Recurso MCP '{uri}' no encontrado"
        )
    content = await _read_resource_content(uri, user_id, user_repo)
    return schemas_agent.MCPResourceReadResponse(
        uri=uri, mime_type=resource.mime_type, content=content
    )


async def _read_resource_content(
    uri: str, user_id: int, user_repo: crud_user.UserRepository = None
) -> Any:
    if uri == "pangea://user/profile":
        if user_repo:
            user = await user_repo.get_user_by_id(user_id)
            if user:
                return {
                    "user_id": user.id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "picture": user.picture,
                    "created_at": str(user.created_at),
                }
        return {"user_id": user_id, "source": "pangea_api"}
    elif uri == "pangea://calendar/meets":
        return {"message": "Consulta el endpoint /calendar/meets para datos en tiempo real"}
    elif uri == "pangea://riot/accounts":
        return {
            "message": "Consulta el endpoint /users/{user_id}/riot-accounts para datos en tiempo real"
        }
    return None


# =============================================
# MCP Prompts
# =============================================


def list_prompts() -> schemas_agent.MCPPromptListResponse:
    return schemas_agent.MCPPromptListResponse(prompts=MCP_PROMPTS)


def get_prompt(
    name: str,
    arguments: dict,
) -> schemas_agent.MCPPromptGetResponse:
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
                    role="system", content=settings.AGENT_SYSTEM_PROMPT
                )
            ],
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
                    ),
                )
            ],
        )

    return schemas_agent.MCPPromptGetResponse(description=prompt.description, messages=[])
