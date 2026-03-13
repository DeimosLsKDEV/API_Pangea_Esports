from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Any
from datetime import datetime as dt


# =============================================
# Schemas de Conversación
# =============================================

class ConversationBase(BaseModel):
    title: Optional[str] = Field(None, description="Título de la conversación")


class ConversationCreate(ConversationBase):
    pass


class Conversation(ConversationBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: dt
    updated_at: Optional[dt]


# =============================================
# Schemas de Mensaje
# =============================================

class MessageBase(BaseModel):
    role: str = Field(..., description="Rol del mensaje: user, assistant, system")
    content: str = Field(..., description="Contenido del mensaje")


class MessageCreate(MessageBase):
    pass


class Message(MessageBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    conversation_id: int
    created_at: dt


class ConversationWithMessages(Conversation):
    messages: List[Message] = Field(default_factory=list)


ConversationWithMessages.model_rebuild()


# =============================================
# Schemas de Chat (Endpoint general para frontend)
# =============================================

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4096, description="Mensaje del usuario")
    conversation_id: Optional[int] = Field(None, description="ID de conversación existente (None usa la conversación activa del usuario o crea una nueva)")


class ChatResponse(BaseModel):
    conversation_id: int = Field(..., description="ID de la conversación")
    message: str = Field(..., description="Respuesta del agente IA")
    role: str = Field(default="assistant", description="Rol del mensaje de respuesta")


# =============================================
# Schemas MCP - Model Context Protocol
# =============================================

class MCPToolParameter(BaseModel):
    name: str = Field(..., description="Nombre del parámetro")
    type: str = Field(..., description="Tipo del parámetro")
    description: str = Field("", description="Descripción del parámetro")
    required: bool = Field(False, description="Si el parámetro es obligatorio")


class MCPTool(BaseModel):
    name: str = Field(..., description="Nombre de la herramienta")
    description: str = Field(..., description="Descripción de la herramienta")
    parameters: List[MCPToolParameter] = Field(default_factory=list)


class MCPToolListResponse(BaseModel):
    tools: List[MCPTool] = Field(default_factory=list)


class MCPToolCallRequest(BaseModel):
    name: str = Field(..., description="Nombre de la herramienta a ejecutar")
    arguments: dict = Field(default_factory=dict, description="Argumentos de la herramienta")


class MCPToolCallResponse(BaseModel):
    tool_name: str = Field(..., description="Nombre de la herramienta ejecutada")
    success: bool = Field(..., description="Si la ejecución fue exitosa")
    result: Any = Field(None, description="Resultado de la ejecución")
    error: Optional[str] = Field(None, description="Mensaje de error si falló")


class MCPResource(BaseModel):
    uri: str = Field(..., description="URI del recurso")
    name: str = Field(..., description="Nombre del recurso")
    description: str = Field("", description="Descripción del recurso")
    mime_type: str = Field("application/json", description="Tipo MIME del recurso")


class MCPResourceListResponse(BaseModel):
    resources: List[MCPResource] = Field(default_factory=list)


class MCPResourceReadRequest(BaseModel):
    uri: str = Field(..., description="URI del recurso a leer")


class MCPResourceReadResponse(BaseModel):
    uri: str = Field(..., description="URI del recurso leído")
    mime_type: str = Field("application/json")
    content: Any = Field(None, description="Contenido del recurso")


class MCPPrompt(BaseModel):
    name: str = Field(..., description="Nombre del prompt")
    description: str = Field("", description="Descripción del prompt")
    arguments: List[MCPToolParameter] = Field(default_factory=list)


class MCPPromptListResponse(BaseModel):
    prompts: List[MCPPrompt] = Field(default_factory=list)


class MCPPromptGetRequest(BaseModel):
    name: str = Field(..., description="Nombre del prompt")
    arguments: dict = Field(default_factory=dict, description="Argumentos del prompt")


class MCPPromptMessage(BaseModel):
    role: str = Field(..., description="Rol del mensaje")
    content: str = Field(..., description="Contenido del mensaje")


class MCPPromptGetResponse(BaseModel):
    description: str = Field("", description="Descripción del prompt")
    messages: List[MCPPromptMessage] = Field(default_factory=list)
