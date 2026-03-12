from typing import Optional, List
from datetime import datetime
from app.schemas import schemas_calendar
from app.cruds import crud_calendar, crud_user
from app.exceptions import exceptions_utils
from app.services import services_google_calendar


async def get_meet_by_id(
    meet_id: int,
    meet_repository: crud_calendar.MeetRepository
) -> schemas_calendar.Meet:
    meet = await meet_repository.get_meet_by_id(meet_id=meet_id)
    if not meet:
        raise exceptions_utils.NotFoundException(
            detail=f"Reunión con ID {meet_id} no encontrada"
        )
    return meet


async def get_meets_by_user_id(
    user_id: int,
    skip: int,
    limit: int,
    meet_repository: crud_calendar.MeetRepository,
) -> List[schemas_calendar.Meet]:
    return await meet_repository.get_meets_by_user_id(user_id=user_id, skip=skip, limit=limit)


async def create_meet(
    current_user_id: int,
    participant_ids: List[int],
    meet_datetime: datetime,
    summary: str,
    duration_minutes: int,
    meet_repository: crud_calendar.MeetRepository,
    user_repository: crud_user.UserRepository,
) -> schemas_calendar.Meet:
    # Obtener el usuario creador (autenticado)
    creator = await user_repository.get_user_by_id(user_id=current_user_id)
    if not creator:
        raise exceptions_utils.NotFoundException(
            detail=f"Usuario creador con ID {current_user_id} no encontrado"
        )

    if not creator.google_refresh_token:
        raise exceptions_utils.BadRequestException(
            detail="No tienes un refresh token de Google. Debes volver a iniciar sesión con Google."
        )

    # Obtener participantes adicionales
    participants = [creator]
    for uid in participant_ids:
        if uid == current_user_id:
            continue
        user = await user_repository.get_user_by_id(user_id=uid)
        if not user:
            raise exceptions_utils.NotFoundException(
                detail=f"Usuario participante con ID {uid} no encontrado"
            )
        participants.append(user)

    attendees_emails = [u.email for u in participants]

    # Validar solapamiento de reuniones para todos los participantes
    all_user_ids = [u.id for u in participants]
    conflicts = await meet_repository.get_overlapping_meets(
        user_ids=all_user_ids,
        meet_datetime=meet_datetime,
        duration_minutes=duration_minutes,
    )
    if conflicts:
        conflicting_users = set(c["user_id"] for c in conflicts)
        conflicting_meets = set(c["summary"] for c in conflicts)
        raise exceptions_utils.ConflictException(
            detail=f"La reunión se solapa con reuniones existentes ({', '.join(conflicting_meets)}) "
                   f"para los usuarios con IDs: {', '.join(str(uid) for uid in conflicting_users)}"
        )

    result = await services_google_calendar.create_google_meet_event(
        summary=summary,
        meet_datetime=meet_datetime,
        refresh_token=creator.google_refresh_token,
        duration_minutes=duration_minutes,
        attendees_emails=attendees_emails,
    )

    meet = await meet_repository.create_meet(
        meet_datetime=meet_datetime,
        meet_url=result["meet_url"],
        summary=summary,
        duration_minutes=duration_minutes,
        google_event_id=result["event_id"],
    )

    participant_repository = crud_calendar.MeetParticipantRepository(db=meet_repository.db)
    for user in participants:
        await participant_repository.add_participant(meet_id=meet.id, user_id=user.id)

    return meet


async def delete_meet(
    meet_id: int,
    current_user_id: int,
    meet_repository: crud_calendar.MeetRepository,
    user_repository: crud_user.UserRepository,
) -> None:
    meet = await meet_repository.get_meet_by_id(meet_id=meet_id)
    if not meet:
        raise exceptions_utils.NotFoundException(
            detail=f"Reunión con ID {meet_id} no encontrada"
        )

    # Eliminar de Google Calendar si hay event_id
    if meet.google_event_id:
        creator = await user_repository.get_user_by_id(user_id=current_user_id)
        if creator and creator.google_refresh_token:
            await services_google_calendar.delete_google_calendar_event(
                event_id=meet.google_event_id,
                refresh_token=creator.google_refresh_token,
            )

    # Eliminar participantes y luego el meet
    participant_repository = crud_calendar.MeetParticipantRepository(db=meet_repository.db)
    await participant_repository.delete_participants_by_meet_id(meet_id=meet_id)
    await meet_repository.delete_meet(meet_id=meet_id)
