from app.exceptions import exceptions_utils


class GoogleCalendarEventCreationException(exceptions_utils.ServerException):
    """Error al crear evento en Google Calendar"""
    def __init__(self, error_detail: str = ""):
        super().__init__(
            detail="Error al crear evento en Google Calendar",
            details={"error_detail": error_detail} if error_detail else {}
        )


class GoogleCalendarAuthException(exceptions_utils.ServerException):
    """Error de autenticación con Google Calendar"""
    def __init__(self, error_detail: str = ""):
        super().__init__(
            detail="Error de autenticación con Google Calendar API",
            details={"error_detail": error_detail} if error_detail else {}
        )


class GoogleCalendarEventDeletionException(exceptions_utils.ServerException):
    """Error al eliminar evento en Google Calendar"""
    def __init__(self, error_detail: str = ""):
        super().__init__(
            detail="Error al eliminar evento en Google Calendar",
            details={"error_detail": error_detail} if error_detail else {}
        )
