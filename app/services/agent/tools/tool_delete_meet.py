from typing import Any, Dict

from app.schemas import schemas_agent
from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry
from app.services import services_calendar


class DeleteMeetTool(BaseTool):
    name = "delete_meet"
    description = (
        "Elimina una reunión existente del usuario por su ID. "
        "También la elimina de Google Calendar."
    )
    parameters = [
        schemas_agent.MCPToolParameter(
            name="meet_id",
            type="integer",
            description="ID de la reunión a eliminar",
            required=True,
        ),
    ]

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        if not context.meet_repo or not context.user_repo:
            raise ValueError("Se requieren los repositorios de reuniones y usuario")

        meet_id = arguments.get("meet_id")
        if not meet_id:
            raise ValueError("Se requiere el parámetro 'meet_id'")

        # Verificar que el usuario es participante de la reunión
        meet = await context.meet_repo.get_meet_by_id(int(meet_id))
        if not meet:
            raise ValueError(f"No se encontró la reunión con ID {meet_id}")

        user_meets = await context.meet_repo.get_meets_by_user_id(
            user_id=context.user_id, skip=0, limit=1000
        )
        user_meet_ids = {m.id for m in user_meets}
        if int(meet_id) not in user_meet_ids:
            raise ValueError("No tienes permisos para eliminar esta reunión")

        await services_calendar.delete_meet(
            meet_id=int(meet_id),
            current_user_id=context.user_id,
            meet_repository=context.meet_repo,
            user_repository=context.user_repo,
        )

        return {
            "meet_id": meet_id,
            "message": f"Reunión '{meet.summary}' eliminada exitosamente.",
        }


ToolRegistry.register(DeleteMeetTool())
