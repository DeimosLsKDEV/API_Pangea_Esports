from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from datetime import datetime


class RiotRole(str, Enum):
    TOP = "TOP"
    JUNGLE = "JUNGLE"
    MIDDLE = "MIDDLE"
    BOTTOM = "BOTTOM"
    UTILITY = "UTILITY"


class AdviceCategory(str, Enum):
    """Categoría de prioridad del consejo."""
    URGENT = "urgent"
    NEEDS_IMPROVEMENT = "needs_improvement"
    ACCEPTABLE = "acceptable"
    GOOD = "good"
    EXCELLENT = "excellent"


class AnalysisAdvice(BaseModel):
    """Un consejo individual del análisis con su categoría de prioridad."""
    text: str = Field(..., description="Texto del consejo o hallazgo")
    category: AdviceCategory = Field(..., description="Categoría de prioridad del consejo")
    metric: Optional[str] = Field(None, description="Métrica relacionada (ej: kda, cs_per_min)")


class RiotAnalysisRequest(BaseModel):
    puuid: str = Field(..., description="PUUID de la cuenta Riot a analizar")
    roles: List[RiotRole] = Field(..., min_length=1, description="Lista de roles a analizar (TOP, JUNGLE, MIDDLE, BOTTOM, UTILITY)")
    match_count: int = Field(default=30, ge=1, le=100, description="Cantidad de partidas recientes a analizar")


class RiotRoleAnalysis(BaseModel):
    """Análisis de rendimiento para un rol específico."""
    role: str = Field(..., description="Rol analizado")
    matches_analyzed: int = Field(..., description="Cantidad de partidas encontradas para ese rol")
    strengths: List[AnalysisAdvice] = Field(..., description="Lista de fortalezas del jugador")
    improvements: List[AnalysisAdvice] = Field(..., description="Lista de áreas de mejora del jugador")
    summary: str = Field(..., description="Resumen general breve del análisis")


class RiotAnalysisResponse(BaseModel):
    puuid: str = Field(..., description="PUUID de la cuenta analizada")
    gamertag: str = Field(..., description="Gamertag de la cuenta analizada")
    total_matches_reviewed: int = Field(..., description="Total de partidas revisadas")
    analyses: List[RiotRoleAnalysis] = Field(..., description="Lista de análisis por rol")
    detail: Optional[str] = Field(None, description="Mensaje informativo cuando no hay datos suficientes")


# ── Historial de análisis ──

class AnalysisHistoryRoleDetail(BaseModel):
    """Fortalezas y mejoras de un rol en una revisión."""
    role: str = Field(..., description="Rol analizado")
    matches_analyzed: int = Field(..., description="Partidas analizadas para este rol")
    created_at: datetime = Field(..., description="Fecha y hora en que se generó este análisis de rol (UTC)")
    strengths: List[AnalysisAdvice] = Field(..., description="Fortalezas del jugador en este rol")
    improvements: List[AnalysisAdvice] = Field(..., description="Áreas de mejora en este rol")


class AnalysisHistoryEntry(BaseModel):
    """Una revisión individual del historial."""
    puuid: str = Field(..., description="PUUID de la cuenta analizada")
    gamertag: str = Field(..., description="Gamertag asociado")
    analyzed_at: datetime = Field(..., description="Fecha y hora del análisis (UTC)")
    total_matches_reviewed: int = Field(..., description="Total de partidas revisadas")
    roles: List[AnalysisHistoryRoleDetail] = Field(..., description="Detalle por rol")


class AnalysisHistoryResponse(BaseModel):
    """Respuesta del historial de análisis."""
    puuid: str
    gamertag: str
    total_reviews: int = Field(..., description="Cantidad total de revisiones")
    history: List[AnalysisHistoryEntry] = Field(..., description="Lista de revisiones ordenadas por fecha")
