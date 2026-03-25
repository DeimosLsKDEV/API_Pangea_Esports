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


class RiotPositionResponse(BaseModel):
    """Posición de LoL asociada a una cuenta Riot"""
    id: int = Field(..., description="ID de la posición")
    name: str = Field(..., description="Nombre de la posición (TOP, JUNGLE, MIDDLE, BOTTOM, UTILITY)")


class UserRiotAccountDetailResponse(BaseModel):
    """Schema de respuesta para cuenta Riot con datos del summoner"""
    id: int = Field(..., description="ID del registro de cuenta Riot")
    gamertag: str = Field(..., description="Gamertag del jugador (gameName#tagLine)")
    profileicon: Optional[str] = Field(None, description="URL del ícono de perfil")
    summonerLevel: Optional[int] = Field(None, description="Nivel del invocador")
    positions: list[RiotPositionResponse] = Field(default_factory=list, description="Posiciones de LoL asociadas a esta cuenta")

