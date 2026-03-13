from typing import Any, Dict

from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry


class GetUserInfoTool(BaseTool):
    name = "get_user_info"
    description = (
        "Obtiene el perfil completo del usuario autenticado: "
        "nombre, email, foto de perfil y fecha de registro"
    )
    parameters = []

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        if not context.user_repo:
            return {"user_id": context.user_id, "status": "authenticated"}

        user = await context.user_repo.get_user_by_id(context.user_id)
        if not user:
            return {"user_id": context.user_id, "status": "authenticated"}

        return {
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "picture": user.picture,
            "created_at": str(user.created_at),
        }


ToolRegistry.register(GetUserInfoTool())
