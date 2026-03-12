from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

from app.schemas import schemas_user


class UserResponse(schemas_user.User):
    """Schema de respuesta para usuario"""
    pass


class UserRiotAccountResponse(schemas_user.UserRiotAccount):
    """Schema de respuesta para cuenta Riot de usuario"""
    pass


class UserRiotAccountDetailResponse(BaseModel):
    """Schema de respuesta para cuenta Riot con datos del summoner"""
    id: int = Field(..., description="ID del registro de cuenta Riot")
    gamertag: str = Field(..., description="Gamertag del jugador (gameName#tagLine)")
    profileicon: Optional[str] = Field(None, description="URL del ícono de perfil")
    summonerLevel: Optional[int] = Field(None, description="Nivel del invocador")

