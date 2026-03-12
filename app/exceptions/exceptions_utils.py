from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class ErrorResponse(BaseModel):
    """Response de error genérico"""
    detail: str = Field(..., description="Descripción del error")
    status_code: int = Field(..., description="Código de estado HTTP")


# Excepciones reales heredadas de Exception

class BaseApiException(Exception):
    """Excepción base para todas las excepciones de la API"""
    def __init__(self, detail: str, status_code: int, details: Optional[Dict[str, Any]] = None):
        self.detail = detail
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.detail)


class NotFoundException(BaseApiException):
    """Excepción para recurso no encontrado (404)"""
    def __init__(self, detail: str = "El recurso solicitado no fue encontrado", details: Optional[Dict[str, Any]] = None):
        super().__init__(detail, 404, details)


class UnauthorizedException(BaseApiException):
    """Excepción para no autorizado (401)"""
    def __init__(self, detail: str = "Credenciales inválidas o expiradas", details: Optional[Dict[str, Any]] = None):
        super().__init__(detail, 401, details)


class BadRequestException(BaseApiException):
    """Excepción para solicitud malformada (400)"""
    def __init__(self, detail: str = "La solicitud contiene parámetros inválidos", details: Optional[Dict[str, Any]] = None):
        super().__init__(detail, 400, details)


class ServerException(BaseApiException):
    """Excepción para error interno del servidor (500)"""
    def __init__(self, detail: str = "Error interno del servidor. Por favor intenta más tarde.", details: Optional[Dict[str, Any]] = None):
        super().__init__(detail, 500, details)


class ForbiddenException(BaseApiException):
    """Excepción para acceso denegado (403)"""
    def __init__(self, detail: str = "No tienes permisos para acceder a este recurso", details: Optional[Dict[str, Any]] = None):
        super().__init__(detail, 403, details)


class ConflictException(BaseApiException):
    """Excepción para conflicto (409)"""
    def __init__(self, detail: str = "El recurso ya existe o hay un conflicto con la solicitud", details: Optional[Dict[str, Any]] = None):
        super().__init__(detail, 409, details)


class ValidationException(BaseApiException):
    """Excepción para error de validación (422)"""
    def __init__(self, detail: str = "Los datos proporcionados no son válidos", details: Optional[Dict[str, Any]] = None):
        super().__init__(detail, 422, details)


# Modelos de respuesta de error (para documentación OpenAPI)



class NotFoundErrorResponse(ErrorResponse):
    """Response 404 - Recurso no encontrado"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "El recurso solicitado no fue encontrado",
                "status_code": 404
            }
        }
    }


class UnauthorizedErrorResponse(ErrorResponse):
    """Response 401 - No autorizado"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Credenciales inválidas o expiradas",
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
                "detail": "La solicitud contiene parámetros inválidos",
                "status_code": 400
            }
        }
    }


class ServerErrorResponse(ErrorResponse):
    """Response 5xx - Error interno del servidor"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Error interno del servidor. Por favor intenta más tarde.",
                "status_code": 500
            }
        }
    }


class ForbiddenErrorResponse(ErrorResponse):
    """Response 403 - Acceso denegado"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "No tienes permisos para acceder a este recurso",
                "status_code": 403
            }
        }
    }


class ConflictErrorResponse(ErrorResponse):
    """Response 409 - Conflicto"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "El recurso ya existe o hay un conflicto con la solicitud",
                "status_code": 409
            }
        }
    }


class ValidationErrorResponse(ErrorResponse):
    """Response 422 - Error de validación"""
    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Los datos proporcionados no son válidos",
                "status_code": 422
            }
        }
    }
    