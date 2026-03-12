from fastapi import APIRouter, Depends, HTTPException, status, Query
from slowapi.util import get_remote_address
from slowapi import Limiter
from app.DTO import DTO_calendar
from app.services import services_calendar
from app.exceptions import exceptions_utils
from app.dependency import dependency_calendar, dependency_user, dependency_auth
from app.cruds import crud_calendar, crud_user
from app.schemas import schemas_calendar, schemas_auth
from typing import List

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


# ==================== MEETS ====================

@router.get(
    "/meets/{meet_id}",
    response_model=DTO_calendar.MeetResponse,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def get_meet_by_id(
    meet_id: int,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    meet_repository: crud_calendar.MeetRepository = Depends(dependency_calendar.get_meet_repository),
) -> DTO_calendar.MeetResponse:
    try:
        meet = await services_calendar.get_meet_by_id(
            meet_id=meet_id,
            meet_repository=meet_repository,
        )
        return DTO_calendar.MeetResponse.model_validate(meet.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


@router.get(
    "/meets",
    response_model=List[DTO_calendar.MeetResponse],
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def get_my_meets(
    skip: int = Query(0, ge=0, description="Número de registros a saltar"),
    limit: int = Query(100, ge=1, le=1000, description="Número máximo de registros a devolver"),
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    meet_repository: crud_calendar.MeetRepository = Depends(dependency_calendar.get_meet_repository),
) -> List[DTO_calendar.MeetResponse]:
    try:
        meets = await services_calendar.get_meets_by_user_id(
            user_id=current_user.id, skip=skip, limit=limit,
            meet_repository=meet_repository,
        )
        return [DTO_calendar.MeetResponse.model_validate(m.model_dump()) for m in meets]
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


@router.post(
    "/meets",
    response_model=DTO_calendar.MeetResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        409: {"model": exceptions_utils.ConflictErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def create_meet(
    meet_data: schemas_calendar.MeetCreate,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    meet_repository: crud_calendar.MeetRepository = Depends(dependency_calendar.get_meet_repository),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories)
) -> DTO_calendar.MeetResponse:
    try:
        meet = await services_calendar.create_meet(
            current_user_id=current_user.id,
            participant_ids=meet_data.participant_ids,
            meet_datetime=meet_data.datetime,
            summary=meet_data.summary,
            duration_minutes=meet_data.duration_minutes,
            meet_repository=meet_repository,
            user_repository=user_repository,
        )
        return DTO_calendar.MeetResponse.model_validate(meet.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_utils.BadRequestException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail)
    except exceptions_utils.ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


@router.delete(
    "/meets/{meet_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def delete_meet(
    meet_id: int,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    meet_repository: crud_calendar.MeetRepository = Depends(dependency_calendar.get_meet_repository),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
):
    try:
        await services_calendar.delete_meet(
            meet_id=meet_id,
            current_user_id=current_user.id,
            meet_repository=meet_repository,
            user_repository=user_repository,
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
