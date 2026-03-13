from typing import Any, Dict

from app.schemas import schemas_agent
from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry


class GetConversationHistoryTool(BaseTool):
    name = "get_conversation_history"
    description = "Obtiene el historial de una conversación del agente"
    parameters = [
        schemas_agent.MCPToolParameter(
            name="conversation_id",
            type="integer",
            description="ID de la conversación",
            required=True,
        )
    ]

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        conv_id = arguments.get("conversation_id")
        if not conv_id:
            raise ValueError("Se requiere conversation_id")

        conversation = await context.conversation_repo.get_conversation_with_messages(
            int(conv_id)
        )
        if not conversation or conversation.user_id != context.user_id:
            raise ValueError("Conversación no encontrada o sin permisos")

        return {
            "conversation_id": conversation.id,
            "title": conversation.title,
            "messages_count": len(conversation.messages),
        }


ToolRegistry.register(GetConversationHistoryTool())
