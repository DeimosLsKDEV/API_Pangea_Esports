from typing import Optional, List
from app.schemas import schemas_user
from app.cruds import crud_user, crud_user_riot_account
from app.services import services_riot_lol
from app.exceptions import exceptions_utils, exceptions_riot_lol
from app.DTO import DTO_user

DDRAGON_ICON_URL = "https://ddragon.leagueoflegends.com/cdn/16.4.1/img/profileicon/"

async def get_riot_accounts_with_summoner(
    user_id: int,
    user_repository: crud_user.UserRepository,
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository
) -> List[DTO_user.UserRiotAccountDetailResponse]:
    user = await user_repository.get_user_by_id(user_id=user_id)
    if not user:
        raise exceptions_utils.NotFoundException(
            detail=f"Usuario con ID {user_id} no encontrado"
        )

    riot_accounts = await riot_account_repository.get_all_with_positions(user_id)
    results = []
    for account in riot_accounts:
        profileicon = None
        summoner_level = None
        try:
            summoner = await services_riot_lol.get_summoner_by_puuid(account.riot_id)
            profileicon = f"{DDRAGON_ICON_URL}{summoner.profileIconId}.png"
            summoner_level = summoner.summonerLevel
        except exceptions_riot_lol.RiotAPIException:
            pass

        positions = [
            DTO_user.RiotPositionResponse(id=ar.position.id, name=ar.position.name)
            for ar in account.riot_account_roles
            if ar.position
        ]

        results.append(DTO_user.UserRiotAccountDetailResponse(
            id=account.id,
            gamertag=account.gamertag,
            profileicon=profileicon,
            summonerLevel=summoner_level,
            positions=positions,
        ))
    return results


async def add_riot_account_to_user(
    user_id: int,
    gametag: str,
    user_repository: crud_user.UserRepository,
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository
) -> schemas_user.UserRiotAccount:
    
    # Verificar que el usuario existe
    user = await user_repository.get_user_by_id(user_id=user_id)
    if not user:
        raise exceptions_utils.NotFoundException(
            detail=f"Usuario con ID {user_id} no encontrado"
        )
    
    try:
        riot_account = await services_riot_lol.get_riot_puuid_by_gamename(gametag)
    except exceptions_riot_lol.RiotAccountByRiotIdNotFoundException:
        raise exceptions_utils.NotFoundException(
            detail=f"No se encontró el gametag '{gametag}' en Riot"
        )
    except exceptions_riot_lol.RiotAPIUnauthorizedException:
        raise exceptions_utils.ServerException(
            detail="Error de autenticación con la API de Riot"
        )
    except exceptions_riot_lol.RiotAPIRateLimitException:
        raise exceptions_utils.ServerException(
            detail="Límite de solicitudes de la API de Riot excedido"
        )
    except exceptions_riot_lol.RiotAPIBadRequestException:
        raise exceptions_utils.BadRequestException(
            detail="Solicitud inválida a la API de Riot"
        )
    except exceptions_riot_lol.RiotAPIServerException as e:
        raise exceptions_utils.ServerException(
            detail="Error en el servidor de Riot",
            details={"error_detail": str(e)}
        )
    
    # Agregar la cuenta Riot al usuario
    user_riot_account = await riot_account_repository.create_user_riot_account(
        user_id=user_id,
        riot_id=riot_account.puuid,
        nametag=riot_account.gameName + "#" + riot_account.tagLine
    )
    
    return user_riot_account


async def get_all_riot_accounts_for_user(
    user_id: int,
    user_repository: crud_user.UserRepository,
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository
):
    """
    Obtiene todas las cuentas Riot asociadas a un usuario
    
    Args:
        user_id: ID del usuario
        user_repository: Repositorio de usuarios
        riot_account_repository: Repositorio de cuentas Riot
        
    Returns:
        List[UserRiotAccount]: Lista de cuentas Riot del usuario
        
    Raises:
        NotFoundException: Si el usuario no existe
    """
    
    # Verificar que el usuario existe
    user = await user_repository.get_user_by_id(user_id=user_id)
    if not user:
        raise exceptions_utils.NotFoundException(
            detail=f"Usuario con ID {user_id} no encontrado"
        )
    
    riot_accounts = await riot_account_repository.get_all_user_riot_accounts(user_id)
    return riot_accounts


async def delete_riot_account(
    user_id: int,
    riot_account_id: int,
    user_repository: crud_user.UserRepository,
    riot_account_repository: crud_user_riot_account.UserRiotAccountRepository
) -> bool:
    """
    Elimina una cuenta Riot específica de un usuario
    
    Args:
        user_id: ID del usuario
        riot_account_id: ID de la cuenta Riot a eliminar
        user_repository: Repositorio de usuarios
        riot_account_repository: Repositorio de cuentas Riot
        
    Returns:
        bool: True si se eliminó correctamente
        
    Raises:
        NotFoundException: Si el usuario o la cuenta Riot no existe
    """
    
    # Verificar que el usuario existe
    user = await user_repository.get_user_by_id(user_id=user_id)
    if not user:
        raise exceptions_utils.NotFoundException(
            detail=f"Usuario con ID {user_id} no encontrado"
        )
    
    # Eliminar la cuenta Riot
    deleted = await riot_account_repository.delete_user_riot_account_by_id(riot_account_id, user_id)
    if not deleted:
        raise exceptions_utils.NotFoundException(
            detail=f"Cuenta Riot con ID {riot_account_id} no encontrada para el usuario {user_id}"
        )
    
    return deleted

