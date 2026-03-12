from pydantic import BaseModel, Field

class ErrorResponse(BaseModel):
    """Response de error genérico"""
    detail: str = Field(..., description="Descripción del error")
    status_code: int = Field(..., description="Código de estado HTTP")


class NotFoundErrorResponse(ErrorResponse):
    """Response 404 - Cuenta no encontrada"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Cuenta no encontrada para el gamertag: Hassam Malek#JEESS",
                "status_code": 404
            }
        }
    }


class UnauthorizedErrorResponse(ErrorResponse):
    """Response 401 - API key inválida"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "API key de Riot inválida o expirada",
                "status_code": 401
            }
        }
    }


class RateLimitErrorResponse(ErrorResponse):
    """Response 429 - Límite de solicitudes excedido"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Límite de solicitudes excedido. Por favor intenta más tarde.",
                "status_code": 429
            }
        }
    }


class BadRequestErrorResponse(ErrorResponse):
    """Response 400 - Solicitud malformada"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Solicitud malformada",
                "status_code": 400
            }
        }
    }


class ServerErrorResponse(ErrorResponse):
    """Response 5xx - Error del servidor de Riot"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Error en el servidor de Riot. Por favor intenta más tarde.",
                "status_code": 500
            }
        }
    }
    