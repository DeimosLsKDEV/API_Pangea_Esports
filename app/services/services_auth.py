from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt, JWTError
import httpx

from app.settings import settings
from app.schemas import schemas_auth
from app.exceptions import exceptions_utils

GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"


def create_google_authorization_url(state: Optional[str] = None) -> str:
    """Genera la URL de autorización de Google OAuth 2.0"""
    params = {
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile https://www.googleapis.com/auth/calendar",
        "access_type": "offline",
        "prompt": "consent",
    }
    if state:
        params["state"] = state

    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"https://accounts.google.com/o/oauth2/v2/auth?{query}"


async def exchange_code_for_tokens(code: str) -> dict:
    """Intercambia el código de autorización por tokens de Google"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )

    if response.status_code != 200:
        raise exceptions_utils.UnauthorizedException(
            detail="No se pudo intercambiar el código de autorización con Google"
        )

    return response.json()


async def get_google_user_info(access_token: str) -> schemas_auth.GoogleUserInfo:
    """Obtiene la información del usuario desde Google usando el access token"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )

    if response.status_code != 200:
        raise exceptions_utils.UnauthorizedException(
            detail="No se pudo obtener la información del usuario de Google"
        )

    data = response.json()
    return schemas_auth.GoogleUserInfo(
        google_id=data["id"],
        email=data["email"],
        full_name=data.get("name"),
        picture=data.get("picture"),
    )


def create_access_token(user_id: int, email: str) -> schemas_auth.TokenResponse:
    """Crea un JWT access token para el usuario"""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return schemas_auth.TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def verify_access_token(token: str) -> dict:
    """Verifica y decodifica un JWT access token"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        raise exceptions_utils.UnauthorizedException(
            detail="Token inválido o expirado"
        )
