import httpx
from datetime import datetime, timedelta
from typing import List, Optional
from app.settings import settings
from app.exceptions import exceptions_google_calendar
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar"]


def _get_calendar_service(refresh_token: str):
    """Crea y devuelve el servicio de Google Calendar autenticado con OAuth2 del usuario."""
    try:
        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.GOOGLE_OAUTH_CLIENT_ID,
            client_secret=settings.GOOGLE_OAUTH_CLIENT_SECRET,
            scopes=SCOPES,
        )
        service = build("calendar", "v3", credentials=credentials)
        return service
    except Exception as e:
        raise exceptions_google_calendar.GoogleCalendarAuthException(error_detail=str(e))


async def create_google_meet_event(
    summary: str,
    meet_datetime: datetime,
    refresh_token: str,
    duration_minutes: int = 60,
    attendees_emails: Optional[List[str]] = None,
) -> dict:
    """
    Crea un evento en Google Calendar con conferencia de Google Meet.

    Args:
        summary: Título del evento
        meet_datetime: Fecha y hora de inicio
        duration_minutes: Duración en minutos (por defecto 60)
        attendees_emails: Lista de emails de los participantes

    Returns:
        Dict con 'meet_url' y 'event_id'
    """
    try:
        service = _get_calendar_service(refresh_token=refresh_token)

        start = meet_datetime.isoformat()
        end = (meet_datetime + timedelta(minutes=duration_minutes)).isoformat()

        event_body = {
            "summary": summary,
            "start": {
                "dateTime": start,
                "timeZone": settings.GOOGLE_CALENDAR_TIMEZONE,
            },
            "end": {
                "dateTime": end,
                "timeZone": settings.GOOGLE_CALENDAR_TIMEZONE,
            },
            "conferenceData": {
                "createRequest": {
                    "requestId": f"pangea-meet-{int(meet_datetime.timestamp())}",
                    "conferenceSolutionKey": {
                        "type": "hangoutsMeet"
                    }
                }
            },
        }

        if attendees_emails:
            event_body["attendees"] = [{"email": email} for email in attendees_emails]

        event = service.events().insert(
            calendarId=settings.GOOGLE_CALENDAR_ID,
            body=event_body,
            conferenceDataVersion=1,
            sendUpdates="all" if attendees_emails else "none",
        ).execute()

        meet_url = event.get("hangoutLink")
        if not meet_url:
            conference_data = event.get("conferenceData", {})
            entry_points = conference_data.get("entryPoints", [])
            for ep in entry_points:
                if ep.get("entryPointType") == "video":
                    meet_url = ep.get("uri")
                    break

        if not meet_url:
            raise exceptions_google_calendar.GoogleCalendarEventCreationException(
                error_detail="No se pudo obtener la URL de Google Meet del evento creado"
            )

        return {"meet_url": meet_url, "event_id": event.get("id")}

    except exceptions_google_calendar.GoogleCalendarAuthException:
        raise
    except exceptions_google_calendar.GoogleCalendarEventCreationException:
        raise
    except Exception as e:
        raise exceptions_google_calendar.GoogleCalendarEventCreationException(error_detail=str(e))


async def delete_google_calendar_event(
    event_id: str,
    refresh_token: str,
) -> None:
    """Elimina un evento de Google Calendar."""
    try:
        service = _get_calendar_service(refresh_token=refresh_token)
        service.events().delete(
            calendarId=settings.GOOGLE_CALENDAR_ID,
            eventId=event_id,
        ).execute()
    except Exception as e:
        raise exceptions_google_calendar.GoogleCalendarEventDeletionException(error_detail=str(e))
