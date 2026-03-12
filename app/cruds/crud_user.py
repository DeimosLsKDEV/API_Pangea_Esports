from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from app.models.models_users import User
from app.interfaces import user_repository_interface
from app.schemas import schemas_user


class UserRepository(user_repository_interface.UserRepositoryInterface):
    """Implementación del repositorio de usuarios"""
    
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: int) -> Optional[schemas_user.User]:
        """Obtiene un usuario por su ID"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        return schemas_user.User.model_validate(user) if user else None

    async def get_user_by_email(self, email: str) -> Optional[schemas_user.User]:
        """Obtiene un usuario por su email"""
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalars().first()
        return schemas_user.User.model_validate(user) if user else None

    async def create_user(self, email: str) -> schemas_user.User:
        """Crea un nuevo usuario"""
        new_user = User(email=email)
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        return schemas_user.User.model_validate(new_user)

    async def update_user(self, user_id: int, email: Optional[str] = None) -> Optional[schemas_user.User]:
        """Actualiza un usuario existente"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        if not user:
            return None

        if email:
            user.email = email

        await self.db.commit()
        await self.db.refresh(user)
        return schemas_user.User.model_validate(user)

    async def delete_user(self, user_id: int) -> bool:
        """Elimina un usuario"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        if not user:
            return False

        await self.db.delete(user)
        await self.db.commit()
        return True

    async def get_all_users(self, skip: int = 0, limit: int = 100) -> List[schemas_user.User]:
        """Obtiene todos los usuarios con paginación"""
        result = await self.db.execute(select(User).offset(skip).limit(limit))
        users = result.scalars().all()
        return [schemas_user.User.model_validate(user) for user in users]

    async def user_exists(self, user_id: int) -> bool:
        """Verifica si un usuario existe"""
        user = await self.get_user_by_id(user_id)
        return user is not None

    async def get_user_by_google_id(self, google_id: str) -> Optional[schemas_user.User]:
        """Obtiene un usuario por su Google ID"""
        result = await self.db.execute(select(User).where(User.google_id == google_id))
        user = result.scalars().first()
        return schemas_user.User.model_validate(user) if user else None

    async def create_user_from_google(
        self, email: str, google_id: str, full_name: Optional[str] = None, picture: Optional[str] = None, google_refresh_token: Optional[str] = None
    ) -> schemas_user.User:
        """Crea un nuevo usuario a partir de datos de Google OAuth"""
        new_user = User(email=email, google_id=google_id, full_name=full_name, picture=picture, google_refresh_token=google_refresh_token)
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        return schemas_user.User.model_validate(new_user)

    async def update_user_google_info(
        self, user_id: int, google_id: Optional[str] = None, full_name: Optional[str] = None, picture: Optional[str] = None, google_refresh_token: Optional[str] = None
    ) -> Optional[schemas_user.User]:
        """Actualiza la info de Google de un usuario existente"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        if not user:
            return None
        if google_id:
            user.google_id = google_id
        if full_name:
            user.full_name = full_name
        if picture:
            user.picture = picture
        if google_refresh_token:
            user.google_refresh_token = google_refresh_token
        await self.db.commit()
        await self.db.refresh(user)
        return schemas_user.User.model_validate(user)