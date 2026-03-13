from typing import Any, Dict

from app.services import services_user_riot_account
from app.services.agent.tools import BaseTool, ToolContext, ToolRegistry


class ListRiotAccountsTool(BaseTool):
    name = "list_riot_accounts"
    description = (
        "Lista las cuentas de League of Legends (Riot Games) vinculadas al usuario "
        "con su gamertag, icono de perfil y nivel de invocador"
    )
    parameters = []

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> Any:
        if not context.user_repo or not context.riot_account_repo:
            raise ValueError("Se requieren los repositorios de usuario y riot account")

        accounts = await services_user_riot_account.get_riot_accounts_with_summoner(
            user_id=context.user_id,
            user_repository=context.user_repo,
            riot_account_repository=context.riot_account_repo,
        )
        return [
            {
                "id": acc.id,
                "gamertag": acc.gamertag,
                "profileicon": acc.profileicon,
                "summonerLevel": acc.summonerLevel,
            }
            for acc in accounts
        ]


ToolRegistry.register(ListRiotAccountsTool())
