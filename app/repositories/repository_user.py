from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import models_users
from app.interfaces import user_repository_interface


class UserRepository(user_repository_interface.UserRepositoryInterface):
    """Implementación del repositorio de usuarios"""

    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def get_user_by_id(self, user_id: int) -> Optional[models_users.User]:
        """Obtiene un usuario por su ID"""
        result = await self.db_session.execute(
            select(models_users.User).where(models_users.User.id == user_id)
        )
        return result.scalars().first()

    async def get_user_by_email(self, email: str) -> Optional[models_users.User]:
        """Obtiene un usuario por su email"""
        result = await self.db_session.execute(
            select(models_users.User).where(models_users.User.email == email)
        )
        return result.scalars().first()

    async def create_user(self, email: str) -> models_users.User:
        """Crea un nuevo usuario"""
        new_user = models_users.User(email=email)
        self.db_session.add(new_user)
        await self.db_session.commit()
        await self.db_session.refresh(new_user)
        return new_user

    async def update_user(self, user_id: int, email: Optional[str] = None) -> Optional[models_users.User]:
        """Actualiza un usuario existente"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None

        if email:
            user.email = email

        await self.db_session.commit()
        await self.db_session.refresh(user)
        return user

    async def delete_user(self, user_id: int) -> bool:
        """Elimina un usuario"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        await self.db_session.delete(user)
        await self.db_session.commit()
        return True

    async def get_all_users(self, skip: int = 0, limit: int = 100) -> List[models_users.User]:
        """Obtiene todos los usuarios con paginación"""
        result = await self.db_session.execute(
            select(models_users.User).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def user_exists(self, user_id: int) -> bool:
        """Verifica si un usuario existe"""
        user = await self.get_user_by_id(user_id)
        return user is not None
