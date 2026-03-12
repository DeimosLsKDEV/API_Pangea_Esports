from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db
from app.cruds import crud_role
from app.dependency import dependency_auth
from app.schemas import schemas_auth


async def get_role_repository(db: AsyncSession = Depends(get_db)) -> crud_role.RoleRepository:
    return crud_role.RoleRepository(db=db)


async def require_operador_aplicacion(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    role_repository: crud_role.RoleRepository = Depends(get_role_repository),
) -> schemas_auth.AuthenticatedUser:
    roles = await role_repository.get_roles_by_user_id(current_user.id)
    if "Operador_Aplicacion" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere el rol Operador_Aplicacion para esta acción",
        )
    return current_user
