from fastapi import APIRouter, Depends, HTTPException, status, Query
from slowapi.util import get_remote_address
from slowapi import Limiter
from typing import List

from app.DTO import DTO_agent
from app.services import services_agent
from app.exceptions import exceptions_utils, exceptions_agent
from app.dependency import dependency_agent, dependency_auth, dependency_calendar, dependency_user, dependency_user_riot_account
from app.cruds import crud_agent, crud_calendar, crud_user, crud_user_riot_account
from app.schemas import schemas_agent, schemas_auth

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


# =============================================
# CHAT - Endpoint general para el frontend
# =============================================

@router.post(
    "/agent/chat",
    response_model=DTO_agent.ChatResponseDTO,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    },
    summary="Enviar mensaje al agente IA",
    description="Endpoint principal para que el frontend se comunique con el agente IA local. "
                "Envía un mensaje y recibe la respuesta del agente. "
                "Si no se proporciona conversation_id, se crea una nueva conversación.",
)
async def chat_with_agent(
    chat_request: schemas_agent.ChatRequest,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    conversation_repo: crud_agent.AgentConversationRepository = Depends(dependency_agent.get_conversation_repository),
    message_repo: crud_agent.AgentMessageRepository = Depends(dependency_agent.get_message_repository),
    user_repo: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
    riot_account_repo: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository),
    meet_repo: crud_calendar.MeetRepository = Depends(dependency_calendar.get_meet_repository),
) -> DTO_agent.ChatResponseDTO:
    try:
        response = await services_agent.chat(
            user_id=current_user.id,
            message=chat_request.message,
            conversation_id=chat_request.conversation_id,
            conversation_repo=conversation_repo,
            message_repo=message_repo,
            user_repo=user_repo,
            riot_account_repo=riot_account_repo,
            meet_repo=meet_repo,
        )
        return DTO_agent.ChatResponseDTO.model_validate(response.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_utils.ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.detail)
    except exceptions_agent.AgentConnectionException as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=e.detail)
    except exceptions_agent.AgentProcessingException as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=e.detail)


# =============================================
# CONVERSACIONES
# =============================================

@router.get(
    "/agent/conversations",
    response_model=List[DTO_agent.ConversationResponse],
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
    },
    summary="Listar conversaciones del usuario",
)
async def list_conversations(
    skip: int = Query(0, ge=0, description="Número de registros a saltar"),
    limit: int = Query(50, ge=1, le=200, description="Número máximo de registros a devolver"),
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    conversation_repo: crud_agent.AgentConversationRepository = Depends(dependency_agent.get_conversation_repository),
) -> List[DTO_agent.ConversationResponse]:
    conversations = await services_agent.get_conversations(
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        conversation_repo=conversation_repo,
    )
    return [DTO_agent.ConversationResponse.model_validate(c.model_dump()) for c in conversations]


@router.get(
    "/agent/conversations/{conversation_id}",
    response_model=DTO_agent.ConversationWithMessagesResponse,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        403: {"model": exceptions_utils.ForbiddenErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
    },
    summary="Obtener conversación con mensajes",
)
async def get_conversation(
    conversation_id: int,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    conversation_repo: crud_agent.AgentConversationRepository = Depends(dependency_agent.get_conversation_repository),
) -> DTO_agent.ConversationWithMessagesResponse:
    try:
        conversation = await services_agent.get_conversation_detail(
            user_id=current_user.id,
            conversation_id=conversation_id,
            conversation_repo=conversation_repo,
        )
        return DTO_agent.ConversationWithMessagesResponse.model_validate(conversation.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_utils.ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.detail)


@router.post(
    "/agent/conversations",
    response_model=DTO_agent.ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
    },
    summary="Crear nueva conversación",
)
async def create_conversation(
    conversation_data: schemas_agent.ConversationCreate,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    conversation_repo: crud_agent.AgentConversationRepository = Depends(dependency_agent.get_conversation_repository),
) -> DTO_agent.ConversationResponse:
    conversation = await conversation_repo.create_conversation(
        user_id=current_user.id,
        title=conversation_data.title,
    )
    return DTO_agent.ConversationResponse.model_validate(conversation.model_dump())


@router.delete(
    "/agent/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        403: {"model": exceptions_utils.ForbiddenErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
    },
    summary="Eliminar conversación",
)
async def delete_conversation(
    conversation_id: int,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    conversation_repo: crud_agent.AgentConversationRepository = Depends(dependency_agent.get_conversation_repository),
) -> None:
    try:
        await services_agent.delete_conversation(
            user_id=current_user.id,
            conversation_id=conversation_id,
            conversation_repo=conversation_repo,
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_utils.ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.detail)


# =============================================
# MCP - Model Context Protocol Endpoints
# =============================================

@router.get(
    "/agent/mcp/tools/list",
    response_model=DTO_agent.MCPToolListResponseDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
    },
    summary="Listar herramientas MCP disponibles",
    description="Retorna la lista de herramientas (tools) disponibles en el protocolo MCP del agente.",
)
async def mcp_list_tools(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
) -> DTO_agent.MCPToolListResponseDTO:
    tools = services_agent.list_tools()
    return DTO_agent.MCPToolListResponseDTO.model_validate(tools.model_dump())


@router.post(
    "/agent/mcp/tools/call",
    response_model=DTO_agent.MCPToolCallResponseDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
    },
    summary="Ejecutar herramienta MCP",
    description="Ejecuta una herramienta MCP con los argumentos proporcionados.",
)
async def mcp_call_tool(
    tool_call: schemas_agent.MCPToolCallRequest,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    conversation_repo: crud_agent.AgentConversationRepository = Depends(dependency_agent.get_conversation_repository),
    message_repo: crud_agent.AgentMessageRepository = Depends(dependency_agent.get_message_repository),
    user_repo: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
    riot_account_repo: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository),
    meet_repo: crud_calendar.MeetRepository = Depends(dependency_calendar.get_meet_repository),
    meet_participant_repo: crud_calendar.MeetParticipantRepository = Depends(dependency_calendar.get_meet_participant_repository),
) -> DTO_agent.MCPToolCallResponseDTO:
    try:
        result = await services_agent.call_tool(
            tool_name=tool_call.name,
            arguments=tool_call.arguments,
            user_id=current_user.id,
            conversation_repo=conversation_repo,
            message_repo=message_repo,
            user_repo=user_repo,
            riot_account_repo=riot_account_repo,
            meet_repo=meet_repo,
            meet_participant_repo=meet_participant_repo,
        )
        return DTO_agent.MCPToolCallResponseDTO.model_validate(result.model_dump())
    except exceptions_agent.MCPToolNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)


@router.get(
    "/agent/mcp/resources/list",
    response_model=DTO_agent.MCPResourceListResponseDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
    },
    summary="Listar recursos MCP disponibles",
    description="Retorna la lista de recursos disponibles en el protocolo MCP del agente.",
)
async def mcp_list_resources(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
) -> DTO_agent.MCPResourceListResponseDTO:
    resources = services_agent.list_resources()
    return DTO_agent.MCPResourceListResponseDTO.model_validate(resources.model_dump())


@router.post(
    "/agent/mcp/resources/read",
    response_model=DTO_agent.MCPResourceReadResponseDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
    },
    summary="Leer recurso MCP",
    description="Lee el contenido de un recurso MCP por su URI.",
)
async def mcp_read_resource(
    resource_request: schemas_agent.MCPResourceReadRequest,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    user_repo: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
) -> DTO_agent.MCPResourceReadResponseDTO:
    try:
        result = await services_agent.read_resource(
            uri=resource_request.uri,
            user_id=current_user.id,
            user_repo=user_repo,
        )
        return DTO_agent.MCPResourceReadResponseDTO.model_validate(result.model_dump())
    except exceptions_agent.MCPResourceNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)


@router.get(
    "/agent/mcp/prompts/list",
    response_model=DTO_agent.MCPPromptListResponseDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
    },
    summary="Listar prompts MCP disponibles",
    description="Retorna la lista de prompts predefinidos disponibles en el protocolo MCP del agente.",
)
async def mcp_list_prompts(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
) -> DTO_agent.MCPPromptListResponseDTO:
    prompts = services_agent.list_prompts()
    return DTO_agent.MCPPromptListResponseDTO.model_validate(prompts.model_dump())


@router.post(
    "/agent/mcp/prompts/get",
    response_model=DTO_agent.MCPPromptGetResponseDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
    },
    summary="Obtener prompt MCP",
    description="Obtiene un prompt MCP renderizado con los argumentos proporcionados.",
)
async def mcp_get_prompt(
    prompt_request: schemas_agent.MCPPromptGetRequest,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
) -> DTO_agent.MCPPromptGetResponseDTO:
    try:
        result = services_agent.get_prompt(
            name=prompt_request.name,
            arguments=prompt_request.arguments,
        )
        return DTO_agent.MCPPromptGetResponseDTO.model_validate(result.model_dump())
    except exceptions_agent.MCPPromptNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
