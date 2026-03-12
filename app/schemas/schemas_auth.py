from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional


class TokenResponse(BaseModel):
    """Schema para la respuesta del token JWT"""
    access_token: str = Field(..., description="Token de acceso JWT")
    token_type: str = Field(default="bearer", description="Tipo de token")
    expires_in: int = Field(..., description="Tiempo de expiración en segundos")


class GoogleUserInfo(BaseModel):
    """Schema para la info del usuario obtenida de Google"""
    google_id: str = Field(..., description="ID único de Google")
    email: str = Field(..., description="Email del usuario")
    full_name: Optional[str] = Field(None, description="Nombre completo")
    picture: Optional[str] = Field(None, description="URL de la foto de perfil")


class GoogleLoginURL(BaseModel):
    """Schema para la URL de login de Google"""
    authorization_url: str = Field(..., description="URL de autorización de Google")


class AuthenticatedUser(BaseModel):
    """Schema del usuario autenticado extraído del token"""
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="ID del usuario")
    email: str = Field(..., description="Email del usuario")
    full_name: Optional[str] = Field(None, description="Nombre completo")
    picture: Optional[str] = Field(None, description="URL de la foto de perfil")
