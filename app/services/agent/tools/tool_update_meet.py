from datetime import datetime
from typing import Any, Dict

from app.schemas import schemas_agent
from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry


class UpdateMeetTool(BaseTool):
    name = "update_meet"
    description = (
        "Modifica la fecha y hora de una reunión existente del usuario. "
        "Requiere el ID de la reunión y la nueva fecha/hora en formato ISO 8601."
    )
    parameters = [
        schemas_agent.MCPToolParameter(
            name="meet_id",
            type="integer",
            description="ID de la reunión a modificar",
            required=True,
        ),
        schemas_agent.MCPToolParameter(
            name="datetime",
            type="string",
            description="Nueva fecha y hora en formato ISO 8601 (ej: 2026-03-20T16:00:00)",
            required=True,
        ),
    ]

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        if not context.meet_repo:
            raise ValueError("Se requiere el repositorio de reuniones")

        meet_id = arguments.get("meet_id")
        dt_str = arguments.get("datetime")
        if not meet_id:
            raise ValueError("Se requiere el parámetro 'meet_id'")
        if not dt_str:
            raise ValueError("Se requiere el parámetro 'datetime'")

        try:
            new_datetime = datetime.fromisoformat(dt_str)
        except (ValueError, TypeError):
            raise ValueError(
                f"Formato de fecha inválido: '{dt_str}'. Usa ISO 8601 (ej: 2026-03-20T16:00:00)"
            )

        # Verificar que la reunión existe y el usuario es participante
        meet = await context.meet_repo.get_meet_by_id(int(meet_id))
        if not meet:
            raise ValueError(f"No se encontró la reunión con ID {meet_id}")

        user_meets = await context.meet_repo.get_meets_by_user_id(
            user_id=context.user_id, skip=0, limit=1000
        )
        user_meet_ids = {m.id for m in user_meets}
        if int(meet_id) not in user_meet_ids:
            raise ValueError("No tienes permisos para modificar esta reunión")

        updated_meet = await context.meet_repo.update_meet(
            meet_id=int(meet_id), meet_datetime=new_datetime
        )

        if not updated_meet:
            raise ValueError("No se pudo actualizar la reunión")

        return {
            "id": updated_meet.id,
            "summary": updated_meet.summary,
            "datetime": str(updated_meet.datetime),
            "duration_minutes": updated_meet.duration_minutes,
            "meet_url": updated_meet.meet_url,
            "message": f"Reunión '{updated_meet.summary}' actualizada al {new_datetime}.",
        }


ToolRegistry.register(UpdateMeetTool())
