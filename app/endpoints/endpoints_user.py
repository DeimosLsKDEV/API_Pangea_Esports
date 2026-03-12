from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status, Query
from slowapi.util import get_remote_address
from slowapi import Limiter
from app.DTO import DTO_user
from app.services import services_user, services_user_riot_account, services_riot_game
from app.exceptions import exceptions_utils
from app.dependency import dependency_user, dependency_user_riot_account, dependency_auth
from app.cruds import crud_user, crud_user_riot_account
from app.schemas import schemas_user, schemas_auth
from typing import List

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

@router.get(
    "/users/me",
    response_model=DTO_user.UserResponse,
    responses={
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def users_me(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories)
) -> DTO_user.UserResponse:
    try:
        user = await services_user.get_user_by_id(user_id=current_user.id, user_repository=user_repository)
        return DTO_user.UserResponse.model_validate(user.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail
        )
    except exceptions_utils.UnauthorizedException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.detail
        )
    except exceptions_utils.BadRequestException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.detail
        )
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )

@router.get(
    "/users/me/riot-accounts",
    response_model=List[DTO_user.UserRiotAccountDetailResponse],
    responses={
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def get_my_riot_accounts(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository)
) -> List[DTO_user.UserRiotAccountDetailResponse]:
    try:
        return await services_user_riot_account.get_riot_accounts_with_summoner(
            user_id=current_user.id,
            user_repository=user_repository,
            riot_account_repository=riot_account_repository
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail
        )
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )

@router.post(
    "/users",
    response_model=DTO_user.UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"model": exceptions_utils.ConflictErrorResponse},
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)

@router.get(
    "/users",
    response_model=List[DTO_user.UserResponse],
    responses={
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def get_all_users(
    skip: int = Query(0, ge=0, description="Número de registros a saltar"),
    limit: int = Query(100, ge=1, le=1000, description="Número máximo de registros a devolver"),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories)
) -> List[DTO_user.UserResponse]:
    try:
        users = await services_user.get_all_users(skip=skip, limit=limit, user_repository=user_repository)
        return [DTO_user.UserResponse.model_validate(user.model_dump()) for user in users]
    except exceptions_utils.BadRequestException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.detail
        )
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )


@router.post(
    "/users/{user_id}/riot-account",
    response_model=DTO_user.UserRiotAccountResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        409: {"model": exceptions_utils.ConflictErrorResponse},
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def add_riot_account(
    user_id: int,
    gametag: str = Query(..., description="Gametag de Riot (formato: gamename#tagline)"),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository)
) -> DTO_user.UserRiotAccountResponse:
    try:
        riot_account = await services_user_riot_account.add_riot_account_to_user(
            user_id=user_id,
            gametag=gametag,
            user_repository=user_repository,
            riot_account_repository=riot_account_repository
        )
        return DTO_user.UserRiotAccountResponse.model_validate(riot_account.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail
        )
    except exceptions_utils.ConflictException as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.detail
        )
    except exceptions_utils.BadRequestException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.detail
        )
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )


@router.get(
    "/users/{user_id}/riot-accounts",
    response_model=List[DTO_user.UserRiotAccountResponse],
    responses={
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def get_user_riot_accounts(
    user_id: int,
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository)
) -> List[DTO_user.UserRiotAccountResponse]:
    try:
        riot_accounts = await services_user_riot_account.get_all_riot_accounts_for_user(
            user_id=user_id,
            user_repository=user_repository,
            riot_account_repository=riot_account_repository
        )
        return [DTO_user.UserRiotAccountResponse.model_validate(account.model_dump()) for account in riot_accounts]
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail
        )
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )


@router.delete(
    "/users/{user_id}/riot-accounts/{riot_account_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def delete_user_riot_account(
    user_id: int,
    riot_account_id: int,
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository = Depends(dependency_user_riot_account.get_user_riot_account_repository)
):
    try:
        await services_user_riot_account.delete_riot_account(
            user_id=user_id,
            riot_account_id=riot_account_id,
            user_repository=user_repository,
            riot_account_repository=riot_account_repository
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail
        )
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )
    