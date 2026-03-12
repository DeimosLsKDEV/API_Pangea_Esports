from fastapi import APIRouter, Depends, HTTPException, status
from slowapi.util import get_remote_address
from slowapi import Limiter
from app.services import services_role
from app.exceptions import exceptions_utils
from app.dependency import dependency_role, dependency_user
from app.cruds import crud_role, crud_user
from app.schemas import schemas_role, schemas_auth

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post(
    "/roles/assign",
    response_model=schemas_role.UserRoleResponse,
    responses={
        403: {"model": exceptions_utils.ForbiddenErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        409: {"model": exceptions_utils.ConflictErrorResponse},
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    },
)
async def assign_role(
    body: schemas_role.UserRoleAssign,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_role.require_operador_aplicacion),
    role_repository: crud_role.RoleRepository = Depends(dependency_role.get_role_repository),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
) -> schemas_role.UserRoleResponse:
    try:
        return await services_role.assign_role_to_user(
            user_id=body.user_id,
            role_name=body.role_name,
            role_repository=role_repository,
            user_repository=user_repository,
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except exceptions_utils.ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)


@router.post(
    "/roles/remove",
    response_model=schemas_role.UserRoleResponse,
    responses={
        403: {"model": exceptions_utils.ForbiddenErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    },
)
async def remove_role(
    body: schemas_role.UserRoleRemove,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_role.require_operador_aplicacion),
    role_repository: crud_role.RoleRepository = Depends(dependency_role.get_role_repository),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories),
) -> schemas_role.UserRoleResponse:
    try:
        return await services_role.remove_role_from_user(
            user_id=body.user_id,
            role_name=body.role_name,
            role_repository=role_repository,
            user_repository=user_repository,
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
