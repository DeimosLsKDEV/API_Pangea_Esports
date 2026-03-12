from typing import Optional, List
from sqlalchemy.orm import Session
from app.schemas import schemas_user
from app.cruds import crud_user
from app.exceptions import exceptions_utils


async def get_user_by_id(
    user_id: int,
    user_repository: crud_user.UserRepository
) -> schemas_user.User:
    """
    Obtiene un usuario por su ID
    
    Args:
        user_id: ID del usuario a obtener
        user_repository: Repositorio de usuarios
        
    Returns:
        User: Datos del usuario
        
    Raises:
        NotFoundException: Si el usuario no existe
    """
    
    user = await user_repository.get_user_by_id(user_id=user_id)
    
    if not user:
        raise exceptions_utils.NotFoundException(
            detail=f"Usuario con ID {user_id} no encontrado"
        )
    
    return user

async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    user_repository: crud_user.UserRepository = None
) -> List[schemas_user.User]:
    """
    Obtiene todos los usuarios con paginación
    
    Args:
        skip: Número de registros a saltar
        limit: Número máximo de registros a devolver
        user_repository: Repositorio de usuarios
        
    Returns:
        List[User]: Lista de usuarios
    """
    
    users = await user_repository.get_all_users(skip=skip, limit=limit)
    
    return users

