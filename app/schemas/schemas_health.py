from pydantic import BaseModel


class HealthCheckResponse(BaseModel):
    """Schema para la respuesta del endpoint de health check"""
    status: str

    class Config:
        json_schema_extra = {
            "example": {
                "status": "ok"
            }
        }
