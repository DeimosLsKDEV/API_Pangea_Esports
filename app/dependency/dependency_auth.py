from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.deps import get_db
from app.cruds import crud_user
from app.services import services_auth
from app.schemas import schemas_auth
from app.exceptions import exceptions_utils
from sqlalchemy.ext.asyncio import AsyncSession

security_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> schemas_auth.AuthenticatedUser:
    """Dependency que verifica el JWT y retorna el usuario autenticado"""
    try:
        payload = services_auth.verify_access_token(credentials.credentials)
    except exceptions_utils.UnauthorizedException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.detail,
        )

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido: falta el campo sub",
        )

    user_repository = crud_user.UserRepository(db=db)
    user = await user_repository.get_user_by_id(user_id=int(user_id))

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado",
        )

    return schemas_auth.AuthenticatedUser(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        picture=user.picture,
    )
