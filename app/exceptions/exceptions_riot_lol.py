from pydantic import BaseModel
from typing import Optional


class RiotErrorResponse(BaseModel):
    """Schema para errores de la API de Riot"""
    status: dict
    message: Optional[str] = None


class RiotAPIException(Exception):
    """Excepción base para errores de la API de Riot"""
    def __init__(self, status_code: int, message: str, details: Optional[dict] = None):
        self.status_code = status_code
        self.message = message
        self.details = details
        super().__init__(self.message)


class RiotAccountByRiotIdNotFoundException(RiotAPIException):
    """Excepción cuando la cuenta no es encontrada (404)"""
    def __init__(self, gamertag: str):
        super().__init__(
            status_code=404,
            message=f"Cuenta no encontrada para el gamertag: {gamertag}"
        )

class RiotAccountByPuuidNotFoundException(RiotAPIException):
    """Excepción cuando la cuenta no es encontrada (404)"""
    def __init__(self, puuid: str):
        super().__init__(
            status_code=404,
            message=f"Cuenta no encontrada para el puuid: {puuid}"
        )

class RiotAPIRateLimitException(RiotAPIException):
    """Excepción cuando se excede el límite de solicitudes (429)"""
    def __init__(self):
        super().__init__(
            status_code=429,
            message="Límite de solicitudes excedido. Por favor intenta más tarde."
        )


class RiotAPIUnauthorizedException(RiotAPIException):
    """Excepción cuando la API key es inválida (401)"""
    def __init__(self):
        super().__init__(
            status_code=401,
            message="API key de Riot inválida o expirada"
        )


class RiotAPIServerException(RiotAPIException):
    """Excepción para errores del servidor de Riot (5xx)"""
    def __init__(self, status_code: int, details: Optional[str] = None):
        super().__init__(
            status_code=status_code,
            message=f"Error en el servidor de Riot. Por favor intenta más tarde.",
            details={"error_detail": details} if details else None
        )


class RiotAPIBadRequestException(RiotAPIException):
    """Excepción para solicitudes malformadas (400)"""
    def __init__(self, message: str = "Solicitud malformada"):
        super().__init__(
            status_code=400,
            message=message
        )
