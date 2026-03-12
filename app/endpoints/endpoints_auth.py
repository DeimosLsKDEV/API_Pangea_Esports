from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import RedirectResponse
from slowapi.util import get_remote_address
from slowapi import Limiter
from app.DTO import DTO_auth
from app.services import services_auth
from app.exceptions import exceptions_utils
from app.settings import settings
from app.dependency import dependency_auth
from app.cruds import crud_user, crud_role
from app.schemas import schemas_auth
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get(
    "/auth/google/login",
    response_model=DTO_auth.GoogleLoginURLDTO,
    responses={
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def google_login(
    state: str = Query(None, description="Estado opcional para CSRF protection"),
) -> DTO_auth.GoogleLoginURLDTO:
    """Genera la URL de autorización de Google OAuth 2.0"""
    try:
        authorization_url = services_auth.create_google_authorization_url(state=state)
        return DTO_auth.GoogleLoginURLDTO(authorization_url=authorization_url)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al generar la URL de autorización: {str(e)}"
        )

@router.get(
    "/auth/google/callback",
    responses={
        302: {"description": "Redirige al frontend con el token JWT"},
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def google_callback(
    code: str = Query(..., description="Código de autorización de Google"),
    db: AsyncSession = Depends(get_db),
):
    """
    Callback de Google OAuth 2.0.
    Intercambia el código por tokens, obtiene info del usuario,
    crea o actualiza el usuario en DB y redirige al frontend con el JWT.
    """
    try:
        # Intercambiar código por tokens de Google
        tokens = await services_auth.exchange_code_for_tokens(code=code)
        access_token = tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")

        if not access_token:
            raise exceptions_utils.UnauthorizedException(
                detail="No se recibió access_token de Google"
            )

        # Obtener info del usuario desde Google
        google_user = await services_auth.get_google_user_info(access_token=access_token)

        # Buscar o crear usuario en la base de datos
        user_repository = crud_user.UserRepository(db=db)
        user = await user_repository.get_user_by_google_id(google_id=google_user.google_id)

        role_repository = crud_role.RoleRepository(db=db)

        if not user:
            # Verificar si existe un usuario con el mismo email
            user = await user_repository.get_user_by_email(email=google_user.email)
            if user:
                # Vincular cuenta de Google al usuario existente
                user = await user_repository.update_user_google_info(
                    user_id=user.id,
                    google_id=google_user.google_id,
                    full_name=google_user.full_name,
                    picture=google_user.picture,
                    google_refresh_token=refresh_token,
                )
            else:
                # Crear nuevo usuario
                user = await user_repository.create_user_from_google(
                    email=google_user.email,
                    google_id=google_user.google_id,
                    full_name=google_user.full_name,
                    picture=google_user.picture,
                    google_refresh_token=refresh_token,
                )
                # Asignar rol Jugador por defecto
                jugador_role = await role_repository.get_role_by_name("Jugador")
                if jugador_role:
                    await role_repository.assign_role(user.id, jugador_role.id)
        else:
            # Actualizar foto y nombre si cambiaron
            user = await user_repository.update_user_google_info(
                user_id=user.id,
                full_name=google_user.full_name,
                picture=google_user.picture,
                google_refresh_token=refresh_token,
            )

        # Generar JWT
        token_response = services_auth.create_access_token(
            user_id=user.id, email=user.email
        )

        # Redirigir al frontend con el token
        frontend_url = f"{settings.FRONTEND_AUTH_CALLBACK_URL}?token={token_response.access_token}"
        return RedirectResponse(url=frontend_url)

    except exceptions_utils.UnauthorizedException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.detail,
        )
    except exceptions_utils.ServerException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=e.detail,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en el proceso de autenticación: {str(e)}",
        )


@router.post(
    "/auth/refresh",
    response_model=DTO_auth.TokenResponseDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def refresh_token(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
) -> DTO_auth.TokenResponseDTO:
    """Genera un nuevo JWT con tiempo de expiración renovado para el usuario autenticado"""
    try:
        token_response = services_auth.create_access_token(
            user_id=current_user.id, email=current_user.email
        )
        return DTO_auth.TokenResponseDTO.model_validate(token_response.model_dump())
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al refrescar el token: {str(e)}",
        )


@router.get(
    "/auth/me",
    response_model=DTO_auth.AuthenticatedUserDTO,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def auth_me(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
) -> DTO_auth.AuthenticatedUserDTO:
    """Retorna la información del usuario autenticado a partir del JWT"""
    return DTO_auth.AuthenticatedUserDTO.model_validate(current_user.model_dump())
