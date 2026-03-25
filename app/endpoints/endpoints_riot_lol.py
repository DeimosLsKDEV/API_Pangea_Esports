from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from slowapi.util import get_remote_address
from slowapi import Limiter
from app.DTO import DTO_riot_lol, DTO_user
from app.services import services_riot_lol, services_user_riot_account, services_riot_game
from app.exceptions import exceptions_riot_lol, exceptions_utils
from app.dependency import dependency_auth, dependency_user_riot_account, dependency_user
from app.cruds import crud_user_riot_account, crud_user, crud_riot_game
from app.schemas import schemas_auth, schemas_riot_game
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

@router.post(
    "/riot_lol/riot_by_gamename",
    response_model=DTO_riot_lol.RiotAccountResponse,
    responses={
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        409: {"model": exceptions_utils.ConflictErrorResponse},
        429: {"model": exceptions_utils.RateLimitErrorResponse},
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def riot_by_gamename(
    body: DTO_riot_lol.RiotAccountRequest,
    background_tasks: BackgroundTasks,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository),
):
    try:
        # Resolver nombres de posiciones a IDs
        role_names = [r.value for r in body.roles]
        positions = await riot_account_repository.get_positions_by_names(role_names)
        if len(positions) != len(role_names):
            found_names = {p.name for p in positions}
            missing = [n for n in role_names if n not in found_names]
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Las siguientes posiciones no existen en la base de datos: {missing}"
            )
        position_ids = [p.id for p in positions]

        riot_account = await services_riot_lol.get_riot_puuid_by_gamename(body.gamertag)

        await riot_account_repository.create_user_riot_account_with_roles(
            user_id=current_user.id,
            riot_id=riot_account.puuid,
            gamertag=f"{riot_account.gameName}#{riot_account.tagLine}",
            role_ids=position_ids,
        )
        background_tasks.add_task(services_riot_game.sync_matches_background, current_user.id)
        return DTO_riot_lol.RiotAccountResponse.model_validate(riot_account.model_dump())
    except exceptions_riot_lol.RiotAccountByRiotIdNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIUnauthorizedException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIRateLimitException as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIBadRequestException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIServerException as e:
        detail = e.message
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )
        
@router.get(
    "/riot_by_puuid",
    response_model=DTO_riot_lol.RiotAccountResponse,
    responses={
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        429: {"model": exceptions_utils.RateLimitErrorResponse},
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def riot_by_puuid(puuid: str):
    try:
        riot_account = await services_riot_lol.get_riot_by_puuid(puuid)
        return DTO_riot_lol.RiotAccountResponse.model_validate(riot_account.model_dump())
    except exceptions_riot_lol.RiotAccountByPuuidNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIUnauthorizedException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIRateLimitException as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIBadRequestException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message
        )
    except exceptions_riot_lol.RiotAPIServerException as e:
        detail = e.message
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )


@router.post(
    "/riot_lol/matches/sync",
    response_model=schemas_riot_game.RiotGameDetailsSyncResponse,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        429: {"model": exceptions_utils.RateLimitErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    },
)
async def sync_matches(
    match_type: str = Query("ranked", description="Tipo de partida (ranked, normal, etc.)"),
    start: int = Query(0, ge=0, description="Índice de inicio"),
    count: int = Query(20, ge=1, le=100, description="Cantidad de matches a consultar"),
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository),
    db: AsyncSession = Depends(get_db),
) -> schemas_riot_game.RiotGameDetailsSyncResponse:
    try:
        game_details_repository = crud_riot_game.RiotGameDetailsRepository(db=db)
        return await services_riot_game.sync_matches_by_user(
            user_id=current_user.id,
            riot_account_repository=riot_account_repository,
            game_details_repository=game_details_repository,
            match_type=match_type,
            start=start,
            count=count,
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_riot_lol.RiotAPIUnauthorizedException as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=e.message)
    except exceptions_riot_lol.RiotAPIRateLimitException as e:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=e.message)
    except exceptions_riot_lol.RiotAPIBadRequestException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
    except exceptions_riot_lol.RiotAPIServerException as e:
        detail = e.message
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)