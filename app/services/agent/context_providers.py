from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, List, Optional

import structlog

from app.services import services_user_riot_account

if TYPE_CHECKING:
    from app.cruds import crud_user, crud_user_riot_account as crud_riot, crud_calendar

logger = structlog.get_logger(__name__)


# =============================================
# Clase base de proveedor de contexto
# =============================================


class BaseContextProvider(ABC):
    """Para inyectar datos reales al prompt del agente según la intención
    del mensaje. Cada dominio (riot, calendar, etc.) implementa su propio
    proveedor.

    Para agregar un nuevo proveedor:
      1. Crear una clase que herede de ``BaseContextProvider``
      2. Registrarla con ``ContextBuilder.register(MiProvider())``
    """

    @abstractmethod
    def can_handle(self, message: str) -> bool:
        """Retorna True si este proveedor es relevante para el mensaje."""
        ...

    @abstractmethod
    async def get_context(self, user_id: int, **repos: Any) -> str:
        """Obtiene el fragmento de contexto con datos reales."""
        ...


# =============================================
# Registro global de proveedores
# =============================================


class ContextBuilder:
    """Itera sobre los proveedores registrados, detecta cuáles aplican al
    mensaje del usuario y concatena el contexto resultante."""

    _providers: List[BaseContextProvider] = []

    @classmethod
    def register(cls, provider: BaseContextProvider) -> None:
        cls._providers.append(provider)

    @classmethod
    async def build(cls, message: str, user_id: int, **repos: Any) -> str:
        parts: List[str] = []
        for provider in cls._providers:
            if provider.can_handle(message):
                try:
                    ctx = await provider.get_context(user_id=user_id, **repos)
                    if ctx:
                        parts.append(ctx)
                except Exception as e:
                    logger.warning(
                        "context_provider_failed",
                        provider=provider.__class__.__name__,
                        error=str(e),
                    )
        return "\n\n".join(parts)


# =============================================
# Proveedores concretos
# =============================================


class UserIdentityContextProvider(BaseContextProvider):
    """Inyecta el perfil del usuario autenticado. Se activa SIEMPRE."""

    def can_handle(self, message: str) -> bool:
        return True

    async def get_context(self, user_id, **repos) -> str:
        user_repo = repos.get("user_repo")
        if not user_repo:
            return f"[USUARIO AUTENTICADO] ID: {user_id}"

        user = await user_repo.get_user_by_id(user_id)
        if not user:
            return f"[USUARIO AUTENTICADO] ID: {user_id}"

        return (
            "[DATOS REALES - Perfil del usuario autenticado]\n"
            f"- Nombre: {user.full_name or 'No registrado'}\n"
            f"- Email: {user.email}\n"
            f"- Foto de perfil: {user.picture or 'No disponible'}\n"
            f"- Registrado desde: {user.created_at}"
        )


_RIOT_PATTERN = re.compile(
    r"(cuenta|cuentas|league|lol|riot|legends|invocador|summoner|vinculad)",
    re.IGNORECASE,
)


class RiotAccountsContextProvider(BaseContextProvider):
    """Inyecta datos de cuentas Riot cuando el mensaje menciona LoL / Riot."""

    def can_handle(self, message: str) -> bool:
        return bool(_RIOT_PATTERN.search(message))

    async def get_context(self, user_id, **repos) -> str:
        user_repo = repos.get("user_repo")
        riot_account_repo = repos.get("riot_account_repo")
        if not user_repo or not riot_account_repo:
            return ""

        accounts = await services_user_riot_account.get_riot_accounts_with_summoner(
            user_id=user_id,
            user_repository=user_repo,
            riot_account_repository=riot_account_repo,
        )
        if not accounts:
            return "[DATOS REALES] El usuario no tiene cuentas de League of Legends vinculadas."

        accounts_text = "\n".join(
            f"- Gamertag: {a.gamertag}, Nivel de Invocador: {a.summonerLevel or 'N/A'}, "
            f"Icono: {a.profileicon or 'N/A'}"
            for a in accounts
        )
        return (
            f"[DATOS REALES - Cuentas de League of Legends del usuario]\n"
            f"El usuario tiene {len(accounts)} cuenta(s) vinculada(s):\n{accounts_text}"
        )


_CALENDAR_PATTERN = re.compile(
    r"(reuni[oó]n|reuniones|meet|meets|calendario|agenda|cita|"
    r"programad[ao]|agendar|horario|junta|sesi[oó]n|google\s*meet)",
    re.IGNORECASE,
)


class CalendarMeetsContextProvider(BaseContextProvider):
    """Inyecta datos de reuniones cuando el mensaje menciona calendario / reuniones."""

    def can_handle(self, message: str) -> bool:
        return bool(_CALENDAR_PATTERN.search(message))

    async def get_context(self, user_id, **repos) -> str:
        meet_repo = repos.get("meet_repo")
        if not meet_repo:
            return ""

        meets = await meet_repo.get_meets_by_user_id(
            user_id=user_id, skip=0, limit=20
        )
        if not meets:
            return "[DATOS REALES] El usuario no tiene reuniones programadas."

        meets_text = "\n".join(
            f"- ID: {m.id}, Título: {m.summary}, Fecha: {m.datetime}, "
            f"Duración: {m.duration_minutes} min, URL: {m.meet_url}"
            for m in meets
        )
        return (
            f"[DATOS REALES - Reuniones del usuario]\n"
            f"El usuario tiene {len(meets)} reunión(es):\n{meets_text}\n\n"
            "NOTA: Si el usuario quiere crear, modificar o eliminar una reunión, "
            "tienes las herramientas create_meet, update_meet y delete_meet disponibles. "
            "Puedes ejecutarlas directamente."
        )


# Auto-registro de proveedores incluidos (orden importa: identidad siempre primero)
ContextBuilder.register(UserIdentityContextProvider())
ContextBuilder.register(RiotAccountsContextProvider())
ContextBuilder.register(CalendarMeetsContextProvider())
