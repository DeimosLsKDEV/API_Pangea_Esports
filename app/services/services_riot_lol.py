import httpx
from app.settings import settings
from app.schemas import schemas_riot_lol as schemas
from app.exceptions import exceptions_riot_lol
from urllib.parse import quote
import unicodedata

URL_ACCOUNT_BY_PUUID = f"https://{settings.RIOT_LOL_SERVER_LOCATION}.{settings.RIOT_LOL_BASE_URL}/riot/account/v1/accounts/by-puuid/"
URL_ACCOUNT_BY_RIOT_ID = f"https://{settings.RIOT_LOL_SERVER_LOCATION}.{settings.RIOT_LOL_BASE_URL}/riot/account/v1/accounts/by-riot-id/"
URL_SUMMONER_BY_PUUID = f"https://{settings.RIOT_LOL_REGIONAL_SERVER}.{settings.RIOT_LOL_BASE_URL}/lol/summoner/v4/summoners/by-puuid/"
API_RIOT_LOL_HEADERS = {"X-Riot-Token": settings.RIOT_LOL_API_KEY}

async def get_riot_puuid_by_gamename(
    gamertag: str
) -> schemas.RiotAccount:
    gamertag = ''.join(c for c in gamertag if unicodedata.category(c) != 'Cf')
    gamertag = unicodedata.normalize('NFKD', gamertag)
    
    gamename, tagline = gamertag.split("#")
    gamename = gamename.strip()
    tagline = tagline.strip()

    url = f"{URL_ACCOUNT_BY_RIOT_ID}{gamename}/{tagline}"
    headers = API_RIOT_LOL_HEADERS
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            
            if response.status_code == 404:
                raise exceptions_riot_lol.RiotAccountByRiotIdNotFoundException(gamertag)
            elif response.status_code == 401:
                raise exceptions_riot_lol.RiotAPIUnauthorizedException()
            elif response.status_code == 429:
                raise exceptions_riot_lol.RiotAPIRateLimitException()
            elif response.status_code == 400:
                raise exceptions_riot_lol.RiotAPIBadRequestException()
            elif response.status_code >= 500:
                error_detail = response.text if response.text else "Error desconocido del servidor"
                raise exceptions_riot_lol.RiotAPIServerException(response.status_code, error_detail)
            
            response.raise_for_status()
            return schemas.RiotAccount.model_validate(response.json())
    except httpx.RequestError as e:
        raise exceptions_riot_lol.RiotAPIServerException(500) from e
    
async def get_summoner_by_puuid(
    puuid: str
) -> schemas.RiotSummoner:

    url = f"{URL_SUMMONER_BY_PUUID}{puuid}"
    headers = API_RIOT_LOL_HEADERS

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)

            if response.status_code == 404:
                raise exceptions_riot_lol.RiotAccountByPuuidNotFoundException(puuid)
            elif response.status_code in (401, 403):
                raise exceptions_riot_lol.RiotAPIUnauthorizedException()
            elif response.status_code == 429:
                raise exceptions_riot_lol.RiotAPIRateLimitException()
            elif response.status_code == 400:
                raise exceptions_riot_lol.RiotAPIBadRequestException()
            elif response.status_code >= 500:
                error_detail = response.text if response.text else "Error desconocido del servidor"
                raise exceptions_riot_lol.RiotAPIServerException(response.status_code, error_detail)

            response.raise_for_status()
            return schemas.RiotSummoner.model_validate(response.json())
    except httpx.RequestError as e:
        raise exceptions_riot_lol.RiotAPIServerException(500) from e


async def get_riot_by_puuid(
    puuid: str
) -> schemas.RiotAccount:

    url = f"{URL_ACCOUNT_BY_PUUID}{puuid}"
    headers = API_RIOT_LOL_HEADERS
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            
            if response.status_code == 404:
                raise exceptions_riot_lol.RiotAccountByPuuidNotFoundException(puuid)
            elif response.status_code == 401:
                raise exceptions_riot_lol.RiotAPIUnauthorizedException()
            elif response.status_code == 429:
                raise exceptions_riot_lol.RiotAPIRateLimitException()
            elif response.status_code == 400:
                raise exceptions_riot_lol.RiotAPIBadRequestException()
            elif response.status_code >= 500:
                error_detail = response.text if response.text else "Error desconocido del servidor"
                raise exceptions_riot_lol.RiotAPIServerException(response.status_code, error_detail)
            
            response.raise_for_status()
            return schemas.RiotAccount.model_validate(response.json())
    except httpx.RequestError as e:
        raise exceptions_riot_lol.RiotAPIServerException(500) from e