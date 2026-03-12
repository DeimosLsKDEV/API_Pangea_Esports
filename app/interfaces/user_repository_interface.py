from abc import ABC, abstractmethod
from typing import Optional, List
from app.schemas import schemas_user


class UserRepositoryInterface(ABC):
    """Interfaz abstracta para las operaciones de repositorio de usuarios"""

    @abstractmethod
    async def get_user_by_id(self, user_id: int) -> Optional[schemas_user.UserBase]:
        """Obtiene un usuario por su ID"""
        pass

    @abstractmethod
    async def get_user_by_email(self, email: str) -> Optional[schemas_user.UserBase]:
        """Obtiene un usuario por su email"""
        pass

    @abstractmethod
    async def create_user(self, email: str) -> schemas_user.UserBase:
        """Crea un nuevo usuario"""
        pass

    @abstractmethod
    async def update_user(self, user_id: int, email: Optional[str] = None) -> Optional[schemas_user.UserBase]:
        """Actualiza un usuario existente"""
        pass

    @abstractmethod
    async def delete_user(self, user_id: int) -> bool:
        """Elimina un usuario"""
        pass

    @abstractmethod
    async def get_all_users(self, skip: int = 0, limit: int = 100) -> List[schemas_user.UserBase]:
        """Obtiene todos los usuarios con paginación"""
        pass

    @abstractmethod
    async def user_exists(self, user_id: int) -> bool:
        """Verifica si un usuario existe"""
        pass
