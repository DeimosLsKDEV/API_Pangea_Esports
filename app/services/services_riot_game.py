from typing import List
import logging
import httpx

from app.settings import settings
from app.cruds import crud_riot_game, crud_user_riot_account
from app.database import AsyncSessionLocal
from app.schemas import schemas_riot_game
from app.exceptions import exceptions_riot_lol, exceptions_utils

logger = logging.getLogger(__name__)

URL_MATCH_IDS_BY_PUUID = f"https://{settings.RIOT_LOL_SERVER_LOCATION}.{settings.RIOT_LOL_BASE_URL}/lol/match/v5/matches/by-puuid/"
URL_MATCH_BY_ID = f"https://{settings.RIOT_LOL_SERVER_LOCATION}.{settings.RIOT_LOL_BASE_URL}/lol/match/v5/matches/"
API_RIOT_LOL_HEADERS = {"X-Riot-Token": settings.RIOT_LOL_API_KEY}


async def _fetch_match_ids(puuid: str, match_type: str = "ranked", start: int = 0, count: int = 20) -> List[str]:
    url = f"{URL_MATCH_IDS_BY_PUUID}{puuid}/ids"
    params = {"type": match_type, "start": start, "count": count}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=API_RIOT_LOL_HEADERS, params=params)

        if response.status_code == 404:
            raise exceptions_riot_lol.RiotAccountByPuuidNotFoundException(puuid)
        elif response.status_code in (401, 403):
            raise exceptions_riot_lol.RiotAPIUnauthorizedException()
        elif response.status_code == 429:
            raise exceptions_riot_lol.RiotAPIRateLimitException()
        elif response.status_code == 400:
            raise exceptions_riot_lol.RiotAPIBadRequestException()
        elif response.status_code >= 500:
            raise exceptions_riot_lol.RiotAPIServerException(response.status_code, response.text)

        response.raise_for_status()
        return response.json()


async def _fetch_match_details(match_id: str) -> dict:
    url = f"{URL_MATCH_BY_ID}{match_id}"

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=API_RIOT_LOL_HEADERS)

        if response.status_code == 404:
            raise exceptions_riot_lol.RiotAPIBadRequestException(f"Match {match_id} no encontrado")
        elif response.status_code in (401, 403):
            raise exceptions_riot_lol.RiotAPIUnauthorizedException()
        elif response.status_code == 429:
            raise exceptions_riot_lol.RiotAPIRateLimitException()
        elif response.status_code >= 500:
            raise exceptions_riot_lol.RiotAPIServerException(response.status_code, response.text)

        response.raise_for_status()
        return response.json()


async def sync_matches_by_user(
    user_id: int,
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository,
    game_details_repository: crud_riot_game.RiotGameDetailsRepository,
    match_type: str = "ranked",
    start: int = 0,
    count: int = 20,
) -> schemas_riot_game.RiotGameDetailsSyncResponse:
    riot_account = await riot_account_repository.get_user_riot_account_by_user_id(user_id)
    if not riot_account:
        raise exceptions_utils.NotFoundException(
            detail=f"El usuario con ID {user_id} no tiene una cuenta Riot vinculada"
        )

    puuid = riot_account.riot_id

    match_ids = await _fetch_match_ids(puuid, match_type=match_type, start=start, count=count)

    existing_ids = await game_details_repository.get_existing_match_ids(match_ids, user_id)
    new_match_ids = [mid for mid in match_ids if mid not in existing_ids]

    synced_ids = []
    for mid in new_match_ids:
        match_data = await _fetch_match_details(mid)
        await game_details_repository.create(match_id=mid, data=match_data, user_id=user_id)
        synced_ids.append(mid)

    return schemas_riot_game.RiotGameDetailsSyncResponse(
        synced=len(synced_ids),
        total_found=len(match_ids),
        match_ids=synced_ids,
    )


async def sync_matches_background(user_id: int):
    try:
        async with AsyncSessionLocal() as db:
            riot_repo = crud_user_riot_account.UserRiotAccountRepository(db=db)
            game_repo = crud_riot_game.RiotGameDetailsRepository(db=db)
            await sync_matches_by_user(
                user_id=user_id,
                riot_account_repository=riot_repo,
                game_details_repository=game_repo,
            )
    except Exception as e:
        logger.error(f"Error sincronizando matches en background para usuario {user_id}: {e}")
