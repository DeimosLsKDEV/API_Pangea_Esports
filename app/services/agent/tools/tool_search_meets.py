from datetime import datetime, timedelta
from typing import Any, Dict

from app.schemas import schemas_agent
from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry


class SearchMeetsByDateTool(BaseTool):
    name = "search_meets_by_date"
    description = (
        "Busca reuniones del usuario en una fecha específica o rango de fechas. "
        "Acepta una fecha (ej: 2026-03-15) y opcionalmente una fecha fin. "
        "Si solo se envía una fecha, busca todas las reuniones de ese día."
    )
    parameters = [
        schemas_agent.MCPToolParameter(
            name="date",
            type="string",
            description="Fecha de inicio en formato YYYY-MM-DD (ej: 2026-03-15)",
            required=True,
        ),
        schemas_agent.MCPToolParameter(
            name="date_to",
            type="string",
            description="Fecha fin en formato YYYY-MM-DD (opcional). Si no se envía, busca solo en el día de 'date'.",
            required=False,
        ),
    ]

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        if not context.meet_repo:
            raise ValueError("Se requiere el repositorio de reuniones")

        date_str = arguments.get("date")
        if not date_str:
            return {"error": "Se requiere el parámetro 'date' en formato YYYY-MM-DD"}

        try:
            date_from = datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return {"error": f"Formato de fecha inválido: '{date_str}'. Usa YYYY-MM-DD"}

        date_to_str = arguments.get("date_to")
        if date_to_str:
            try:
                date_to = datetime.strptime(date_to_str, "%Y-%m-%d") + timedelta(days=1)
            except ValueError:
                return {"error": f"Formato de fecha fin inválido: '{date_to_str}'. Usa YYYY-MM-DD"}
        else:
            date_to = date_from + timedelta(days=1)

        meets = await context.meet_repo.get_meets_by_user_and_date(
            user_id=context.user_id,
            date_from=date_from,
            date_to=date_to,
        )

        if not meets:
            if date_to_str:
                return {"message": f"No tienes reuniones entre {date_str} y {date_to_str}.", "meets": []}
            return {"message": f"No tienes reuniones el {date_str}.", "meets": []}

        return {
            "total": len(meets),
            "date_range": f"{date_str} - {date_to_str or date_str}",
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


ToolRegistry.register(SearchMeetsByDateTool())
