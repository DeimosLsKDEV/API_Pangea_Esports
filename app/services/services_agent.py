"""
Módulo de compatibilidad — re-exporta las funciones públicas del paquete
``app.services.agent`` para que los imports existentes
(``from app.services import services_agent``) sigan funcionando sin cambios.

La implementación real vive en:
    app/services/agent/
        llm_client.py           -> Cliente LLM abstracto (Ollama, OpenAI…)
        context_providers.py    -> Proveedores de contexto extensibles
        service_chat.py         -> Orquestación del chat
        service_conversation.py -> Gestión de conversaciones
        service_mcp.py          -> Protocolo MCP (tools, resources, prompts)
        tools/                  -> Registro y ejecución de herramientas
"""

# Chat
from app.services.agent.service_chat import chat  # noqa: F401

# Conversaciones
from app.services.agent.service_conversation import (  # noqa: F401
    get_conversations,
    get_conversation_detail,
    delete_conversation,
)

# MCP
from app.services.agent.service_mcp import (  # noqa: F401
    list_tools,
    call_tool,
    list_resources,
    read_resource,  # firma: read_resource(uri, user_id, user_repo=None)
    list_prompts,
    get_prompt,
)
