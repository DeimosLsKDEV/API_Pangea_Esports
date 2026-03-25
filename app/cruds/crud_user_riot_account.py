from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional, List
from app.models import models_users
from app.models.models_users import RiotPosition
from app.schemas import schemas_user


class UserRiotAccountRepository:
    """Repositorio para gestionar cuentas Riot de usuarios"""
    
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_user_riot_account(self, user_id: int, riot_id: str, gamertag: str) -> schemas_user.UserRiotAccount:
        """Crea un nuevo registro de cuenta Riot para un usuario"""
        user_riot_account = models_users.UserRiotAccount(user_id=user_id, riot_id=riot_id, gamertag=gamertag)
        self.db.add(user_riot_account)
        await self.db.commit()
        await self.db.refresh(user_riot_account)
        return schemas_user.UserRiotAccount.model_validate(user_riot_account)

    async def create_user_riot_account_with_roles(self, user_id: int, riot_id: str, gamertag: str, role_ids: List[int]) -> schemas_user.UserRiotAccount:
        """Crea un nuevo registro de cuenta Riot y asocia roles (1-2)"""
        user_riot_account = models_users.UserRiotAccount(user_id=user_id, riot_id=riot_id, gamertag=gamertag)
        self.db.add(user_riot_account)
        await self.db.flush()

        for position_id in role_ids:
            riot_account_role = models_users.RiotAccountRole(
                riot_account_id=user_riot_account.id,
                position_id=position_id,
            )
            self.db.add(riot_account_role)

        await self.db.commit()
        await self.db.refresh(user_riot_account)
        return schemas_user.UserRiotAccount.model_validate(user_riot_account)

    async def validate_position_ids(self, position_ids: List[int]) -> List[RiotPosition]:
        """Valida que los position_ids existan en la tabla riot_position"""
        result = await self.db.execute(
            select(RiotPosition).where(RiotPosition.id.in_(position_ids))
        )
        positions = result.scalars().all()
        return list(positions)

    async def get_positions_by_names(self, names: List[str]) -> List[RiotPosition]:
        """Obtiene posiciones de riot_position por sus nombres"""
        result = await self.db.execute(
            select(RiotPosition).where(RiotPosition.name.in_(names))
        )
        return list(result.scalars().all())

    async def get_user_riot_account_by_user_id(self, user_id: int) -> Optional[schemas_user.UserRiotAccount]:
        """Obtiene la primer cuenta Riot de un usuario"""
        result = await self.db.execute(
            select(models_users.UserRiotAccount).where(models_users.UserRiotAccount.user_id == user_id)
        )
        account = result.scalars().first()
        return schemas_user.UserRiotAccount.model_validate(account) if account else None

    async def get_all_user_riot_accounts(self, user_id: int) -> List[schemas_user.UserRiotAccount]:
        """Obtiene todas las cuentas Riot de un usuario"""
        result = await self.db.execute(
            select(models_users.UserRiotAccount).where(models_users.UserRiotAccount.user_id == user_id)
        )
        accounts = result.scalars().all()
        return [schemas_user.UserRiotAccount.model_validate(account) for account in accounts]

    async def get_all_with_positions(self, user_id: int) -> List[models_users.UserRiotAccount]:
        """Obtiene todas las cuentas Riot de un usuario con sus posiciones cargadas"""
        result = await self.db.execute(
            select(models_users.UserRiotAccount)
            .where(models_users.UserRiotAccount.user_id == user_id)
            .options(
                selectinload(models_users.UserRiotAccount.riot_account_roles)
                .selectinload(models_users.RiotAccountRole.position)
            )
        )
        return list(result.scalars().all())

    async def get_user_riot_account_by_riot_id(self, riot_id: str) -> Optional[schemas_user.UserRiotAccount]:
        """Obtiene la cuenta Riot por riot_id"""
        result = await self.db.execute(
            select(models_users.UserRiotAccount).where(models_users.UserRiotAccount.riot_id == riot_id)
        )
        account = result.scalars().first()
        return schemas_user.UserRiotAccount.model_validate(account) if account else None

    async def delete_user_riot_account(self, user_id: int) -> bool:
        """Elimina la primer cuenta Riot de un usuario"""
        result = await self.db.execute(
            select(models_users.UserRiotAccount).where(models_users.UserRiotAccount.user_id == user_id)
        )
        account = result.scalars().first()
        if not account:
            return False

        await self.db.delete(account)
        await self.db.commit()
        return True

    async def delete_user_riot_account_by_id(self, riot_account_id: int, user_id: int) -> bool:
        """Elimina una cuenta Riot específica por ID, verificando que pertenece al usuario"""
        result = await self.db.execute(
            select(models_users.UserRiotAccount).where(
                models_users.UserRiotAccount.id == riot_account_id,
                models_users.UserRiotAccount.user_id == user_id
            )
        )
        account = result.scalars().first()
        if not account:
            return False

        await self.db.delete(account)
        await self.db.commit()
        return True
