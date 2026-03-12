from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime as dt
from typing import Any, List


class RiotGameDetailsBase(BaseModel):
    match_id: str = Field(..., description="ID del match de Riot")
    user_id: int = Field(..., description="ID del usuario")
    data: dict = Field(..., description="JSON completo del match")


class RiotGameDetails(RiotGameDetailsBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="ID del registro")
    created_at: dt = Field(..., description="Fecha de creación")


class RiotGameDetailsSyncResponse(BaseModel):
    synced: int = Field(..., description="Cantidad de partidas nuevas sincronizadas")
    total_found: int = Field(..., description="Total de match IDs encontrados en Riot API")
    match_ids: List[str] = Field(..., description="Match IDs sincronizados")
