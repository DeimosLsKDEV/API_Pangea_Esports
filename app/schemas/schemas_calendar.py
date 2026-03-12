from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime as dt
from typing import Optional, List


# --- Meet ---

class MeetBase(BaseModel):
    """Schema base para reunión"""
    datetime: dt = Field(..., description="Fecha y hora de la reunión")


class MeetCreate(MeetBase):
    """Schema para crear reunión"""
    participant_ids: List[int] = Field(default_factory=list, description="IDs de otros usuarios participantes (además del creador)")
    summary: str = Field("Reunión Pangea Esports", description="Título del evento en Google Calendar")
    duration_minutes: int = Field(60, ge=15, le=480, description="Duración de la reunión en minutos")


class MeetUpdate(BaseModel):
    """Schema para actualizar reunión"""
    datetime: Optional[dt] = Field(None, description="Nueva fecha y hora de la reunión")


class Meet(MeetBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="ID de la reunión")
    summary: str = Field(..., description="Título de la reunión")
    duration_minutes: int = Field(..., description="Duración en minutos")
    meet_url: str = Field(..., description="URL de Google Meet generada")
    google_event_id: Optional[str] = Field(None, description="ID del evento en Google Calendar")
    created_at: dt = Field(..., description="Fecha de creación")
    updated_at: Optional[dt] = Field(None, description="Fecha de actualización")


class MeetWithParticipants(Meet):
    """Schema de reunión con participantes incluidos"""
    participants: List["MeetParticipant"] = Field(default_factory=list, description="Participantes de la reunión")


# --- MeetParticipant ---

class MeetParticipantBase(BaseModel):
    """Schema base para participante de reunión"""
    meet_id: int = Field(..., description="ID de la reunión")
    user_id: int = Field(..., description="ID del usuario participante")


class MeetParticipantCreate(MeetParticipantBase):
    """Schema para crear participante"""
    pass


class MeetParticipantUpdate(BaseModel):
    """Schema para actualizar participante"""
    assisted: Optional[bool] = Field(None, description="Si el participante asistió")


class MeetParticipant(MeetParticipantBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="ID del registro")
    assisted: Optional[bool] = Field(None, description="Si el participante asistió")
    created_at: dt = Field(..., description="Fecha de creación")
    updated_at: Optional[dt] = Field(None, description="Fecha de actualización")


# Rebuild para resolver la referencia forward de MeetWithParticipants -> MeetParticipant
MeetWithParticipants.model_rebuild()
