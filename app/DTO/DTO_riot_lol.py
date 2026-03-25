from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from enum import Enum


class RiotPositionEnum(str, Enum):
    TOP = "TOP"
    JUNGLE = "JUNGLE"
    MIDDLE = "MIDDLE"
    BOTTOM = "BOTTOM"
    UTILITY = "UTILITY"


class RiotAccountRequest(BaseModel):
    """Request para registrar una cuenta de Riot con roles asociados"""
    gamertag: str = Field(..., description="Gamertag del jugador (ej: Nombre#TAG)")
    roles: List[RiotPositionEnum] = Field(..., description="Posiciones de LoL a asociar (mínimo 1, máximo 2)", min_length=1, max_length=2)

    @field_validator("roles")
    @classmethod
    def validate_unique_roles(cls, v: List[RiotPositionEnum]) -> List[RiotPositionEnum]:
        if len(v) != len(set(v)):
            raise ValueError("Los roles no pueden estar duplicados")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "gamertag": "PlayerName#TAG",
                "roles": ["TOP", "JUNGLE"]
            }
        }
    }


class RiotAccountResponse(BaseModel):
    """Response exitoso con la información de la cuenta de Riot"""
    puuid: str = Field(..., description="Identificador único del jugador")
    gameName: str = Field(..., description="Nombre del jugador")
    tagLine: str = Field(..., description="Etiqueta del jugador")

    model_config = {
        "json_schema_extra": {
            "example": {
                "puuid": "puuid",
                "gameName": "gameName",
                "tagLine": "tagLine"
            }
        }
    }


class RiotSummonerResponse(BaseModel):
    """Response con la información del summoner de LoL"""
    id: str = Field(..., description="ID encriptado del summoner")
    accountId: str = Field(..., description="ID encriptado de la cuenta")
    puuid: str = Field(..., description="PUUID del jugador")
    profileIconId: int = Field(..., description="ID del ícono de perfil")
    revisionDate: int = Field(..., description="Fecha de última revisión (epoch ms)")
    summonerLevel: int = Field(..., description="Nivel del invocador")

