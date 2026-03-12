from pydantic import BaseModel, Field
from typing import Optional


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

