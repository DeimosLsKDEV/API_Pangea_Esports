from datetime import datetime
from typing import Any, Dict

from app.schemas import schemas_agent
from app.services import services_calendar
from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry


class CreateMeetTool(BaseTool):
    name = "create_meet"
    description = (
        "Crea una nueva reunión de Google Meet para el usuario. "
        "Requiere fecha/hora en formato ISO 8601 (ej: 2026-03-15T14:00:00). "
        "Opcionalmente acepta título, duración en minutos e IDs de participantes adicionales."
    )
    parameters = [
        schemas_agent.MCPToolParameter(
            name="datetime",
            type="string",
            description="Fecha y hora de la reunión en formato ISO 8601 (ej: 2026-03-15T14:00:00)",
            required=True,
        ),
        schemas_agent.MCPToolParameter(
            name="summary",
            type="string",
            description="Título de la reunión (por defecto: Reunión Pangea Esports)",
            required=False,
        ),
        schemas_agent.MCPToolParameter(
            name="duration_minutes",
            type="integer",
            description="Duración en minutos (por defecto: 60, mínimo: 15, máximo: 480)",
            required=False,
        ),
        schemas_agent.MCPToolParameter(
            name="participant_ids",
            type="array",
            description="Lista de IDs de usuarios adicionales a invitar",
            required=False,
        ),
    ]

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        if not context.meet_repo or not context.user_repo:
            raise ValueError("Se requieren los repositorios de reuniones y usuario")

        dt_str = arguments.get("datetime")
        if not dt_str:
            raise ValueError("Se requiere el parámetro 'datetime' en formato ISO 8601")

        try:
            meet_datetime = datetime.fromisoformat(dt_str)
        except (ValueError, TypeError):
            raise ValueError(
                f"Formato de fecha inválido: '{dt_str}'. Usa ISO 8601 (ej: 2026-03-15T14:00:00)"
            )

        summary = arguments.get("summary", "Reunión Pangea Esports")
        duration_minutes = arguments.get("duration_minutes", 60)
        participant_ids = arguments.get("participant_ids", [])

        if not 15 <= duration_minutes <= 480:
            raise ValueError("La duración debe estar entre 15 y 480 minutos")

        meet = await services_calendar.create_meet(
            current_user_id=context.user_id,
            participant_ids=participant_ids,
            meet_datetime=meet_datetime,
            summary=summary,
            duration_minutes=duration_minutes,
            meet_repository=context.meet_repo,
            user_repository=context.user_repo,
        )

        return {
            "id": meet.id,
            "summary": meet.summary,
            "datetime": str(meet.datetime),
            "duration_minutes": meet.duration_minutes,
            "meet_url": meet.meet_url,
            "message": f"Reunión '{meet.summary}' creada exitosamente.",
        }


ToolRegistry.register(CreateMeetTool())
