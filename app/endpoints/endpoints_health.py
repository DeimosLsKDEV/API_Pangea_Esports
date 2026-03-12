from fastapi import APIRouter, Depends, HTTPException, status
from slowapi.util import get_remote_address
from slowapi import Limiter
from app.schemas import schemas_health

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

@router.get("/health/health_check", response_model=schemas_health.HealthCheckResponse)
async def health_check():
    return schemas_health.HealthCheckResponse(status="ok")