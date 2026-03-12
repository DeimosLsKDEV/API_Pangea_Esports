from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    """Schema base para usuario"""
    email: str = Field(..., description="Email del usuario")


class UserCreate(UserBase):
    """Schema para crear usuario"""
    pass


class UserUpdate(BaseModel):
    """Schema para actualizar usuario"""
    email: Optional[str] = Field(None, description="Nuevo email del usuario")

class User(UserBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(..., description="ID del usuario")
    full_name: Optional[str] = Field(None, description="Nombre completo del usuario")
    google_id: Optional[str] = Field(None, description="ID de Google del usuario")
    picture: Optional[str] = Field(None, description="URL de la foto de perfil")
    google_refresh_token: Optional[str] = Field(None, description="Refresh token de Google OAuth")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: Optional[datetime] = Field(None, description="Fecha de actualización")


class UserRiotAccountBase(BaseModel):
    """Schema base para cuenta Riot del usuario"""
    riot_id: str = Field(..., description="PUUID de Riot")
    gamertag: str = Field(..., description="Gamertag del jugador (gameName#tagLine)")


class UserRiotAccountCreate(UserRiotAccountBase):
    """Schema para crear cuenta Riot del usuario"""
    user_id: int = Field(..., description="ID del usuario")


class UserRiotAccount(UserRiotAccountBase):
    model_config = ConfigDict(from_attributes=True)
    
    """Schema para cuenta Riot del usuario"""
    id: int = Field(..., description="ID del registro")
    user_id: int = Field(..., description="ID del usuario")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: Optional[datetime] = Field(None, description="Fecha de actualización")

