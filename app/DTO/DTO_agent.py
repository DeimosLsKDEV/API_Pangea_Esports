from pydantic import BaseModel, Field
from typing import Optional, List
from app.schemas import schemas_agent


class ConversationResponse(schemas_agent.Conversation):
    """DTO de respuesta para conversación"""
    pass


class ConversationWithMessagesResponse(schemas_agent.ConversationWithMessages):
    """DTO de respuesta para conversación con mensajes"""
    pass


class MessageResponse(schemas_agent.Message):
    """DTO de respuesta para mensaje"""
    pass


class ChatResponseDTO(schemas_agent.ChatResponse):
    """DTO de respuesta para chat general"""
    pass


class MCPToolListResponseDTO(schemas_agent.MCPToolListResponse):
    """DTO de respuesta para lista de herramientas MCP"""
    pass


class MCPToolCallResponseDTO(schemas_agent.MCPToolCallResponse):
    """DTO de respuesta para ejecución de herramienta MCP"""
    pass


class MCPResourceListResponseDTO(schemas_agent.MCPResourceListResponse):
    """DTO de respuesta para lista de recursos MCP"""
    pass


class MCPResourceReadResponseDTO(schemas_agent.MCPResourceReadResponse):
    """DTO de respuesta para lectura de recurso MCP"""
    pass


class MCPPromptListResponseDTO(schemas_agent.MCPPromptListResponse):
    """DTO de respuesta para lista de prompts MCP"""
    pass


class MCPPromptGetResponseDTO(schemas_agent.MCPPromptGetResponse):
    """DTO de respuesta para obtención de prompt MCP"""
    pass
