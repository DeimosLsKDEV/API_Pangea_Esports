import os
import uvicorn

from app.middlewares import logging_middleware
from app.settings import settings
from app.endpoints import (
    endpoints_health,
    endpoints_riot_lol,
    endpoints_riot_analysis,
    endpoints_user,
    endpoints_calendar,
    endpoints_auth,
    endpoints_role,
    endpoints_agent
)

from app.middlewares import PyInstrumentProfiling
from asgi_correlation_id import CorrelationIdMiddleware
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded


limiter = Limiter(key_func=get_remote_address)

api_pangea_esports = FastAPI(
        title="API PANGEA ESPORTS - Core",
        openapi_url=f"/api/{settings.APP_NAME}/openapi.json",
        docs_url=f"/api/{settings.APP_NAME}/docs",
        redoc_url=None,
        swagger_ui_parameters = {
            "docExpansion":"none",
            "displayRequestDuration": "true",
            "persistAuthorization": "true"
        }
    )
api_pangea_esports.openapi_version = "3.0.3"

api_pangea_esports.state.limiter = limiter
api_pangea_esports.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

origins = [
    "*"
]



# --------------------------------------------------
# -------------------- MIDDLEWARES -----------------
# -------------------------------------------------
api_pangea_esports.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware profiling
if settings.PYTHON_PROFILING:    
    api_pangea_esports.add_middleware(PyInstrumentProfiling, active_profiling=True, profile_format='html')

# Correlation ID middleware to correlate logs of the same request
api_pangea_esports.add_middleware(CorrelationIdMiddleware)

# Logging middleware
api_pangea_esports.middleware("http")(logging_middleware)

api_pangea_esports.include_router(endpoints_health.router, tags=["HEALTH"], prefix=f'/api/{settings.APP_NAME}')
api_pangea_esports.include_router(endpoints_auth.router, tags=["AUTH"], prefix=f'/api/{settings.APP_NAME}')
api_pangea_esports.include_router(endpoints_riot_lol.router, tags=["RIOT LOL"], prefix=f'/api/{settings.APP_NAME}')
api_pangea_esports.include_router(endpoints_user.router, tags=["USER"], prefix=f'/api/{settings.APP_NAME}')
api_pangea_esports.include_router(endpoints_calendar.router, tags=["CALENDAR"], prefix=f'/api/{settings.APP_NAME}')
api_pangea_esports.include_router(endpoints_role.router, tags=["ROLES"], prefix=f'/api/{settings.APP_NAME}')
api_pangea_esports.include_router(endpoints_agent.router, tags=["AGENT"], prefix=f'/api/{settings.APP_NAME}')
api_pangea_esports.include_router(endpoints_riot_analysis.router, tags=["RIOT ANALYSIS"], prefix=f'/api/{settings.APP_NAME}')