from typing import Any, Dict

from app.schemas import schemas_agent
from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry


class ListMeetsTool(BaseTool):
    name = "list_meets"
    description = "Lista las reuniones programadas del usuario con su fecha, título, duración y URL de Google Meet"
    parameters = [
        schemas_agent.MCPToolParameter(
            name="limit",
            type="integer",
            description="Cantidad máxima de reuniones a retornar (por defecto 20)",
            required=False,
        )
    ]

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        if not context.meet_repo:
            raise ValueError("Se requiere el repositorio de reuniones")

        limit = arguments.get("limit", 20)
        meets = await context.meet_repo.get_meets_by_user_id(
            user_id=context.user_id, skip=0, limit=limit
        )

        if not meets:
            return {"message": "No tienes reuniones programadas.", "meets": []}

        return {
            "total": len(meets),
            "meets": [
                {
                    "id": m.id,
                    "summary": m.summary,
                    "datetime": str(m.datetime),
                    "duration_minutes": m.duration_minutes,
                    "meet_url": m.meet_url,
                }
                for m in meets
            ],
        }


ToolRegistry.register(ListMeetsTool())
