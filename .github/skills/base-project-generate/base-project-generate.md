---
name: base-project-generate
description: Applies Clean Architecture principles to all generated code.
  Ensures separation of concerns between controllers, application services,
  domain models, repositories, DTOs, and infrastructure layers.
  Must be used whenever creating endpoints, CRUD operations, services,
  repositories, exceptions, schemas, or project dependencies.
---

# 🏗️ Guía Generalizada para Generar Componentes de API

## 📋 Tabla de Contenidos
1. [Estructura General](#estructura-general)
2. [1. Modelo SQLAlchemy](#1-modelo-sqlalchemy)
3. [2. Schemas Pydantic](#2-schemas-pydantic)
4. [3. DTOs](#3-dtos)
5. [4. Interfaz del Repositorio](#4-interfaz-del-repositorio)
6. [5. CRUD (Repositorio)](#5-crud-repositorio)
7. [6. Servicios](#6-servicios)
8. [7. Dependencias](#7-dependencias)
9. [8. Endpoints](#8-endpoints)
10. [Patrones de Manejo de Errores](#patrones-de-manejo-de-errores)
11. [Flujo Completo - Ejemplo Práctico](#flujo-completo---ejemplo-práctico)

---

## Estructura General

```
app/
├── models/
│   └── models_*.py          # Modelos SQLAlchemy
├── schemas/
│   └── schemas_*.py         # Schemas Pydantic
├── DTO/
│   └── DTO_*.py             # Data Transfer Objects
├── interfaces/
│   └── *_repository_interface.py  # Interfaces abstractas
├── cruds/
│   └── crud_*.py            # Implementación de repositorios
├── services/
│   └── services_*.py        # Lógica de negocios
├── dependency/
│   └── dependency_*.py      # Inyección de dependencias
└── endpoints/
    └── endpoints_*.py       # Rutas y controladores
```

---

## 1. Modelo SQLAlchemy

**Ubicación:** `app/models/models_*.py`

### Convenciones:
- Usar `Mapped[Type]` con SQLAlchemy 2.0
- `from_attributes=True` en schemas para que Pydantic lea atributos
- Relaciones bidireccionales con `relationship` y `back_populates`
- Timestamps automáticos con `server_default` y `onupdate`

### Template:

```python
from sqlalchemy import MetaData, Column, BigInteger, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship, mapped_column, Mapped
from typing import List, Optional
from app.database import Base
from sqlalchemy.sql import func

meta = MetaData()

class {EntityName}(Base):
    __tablename__ = "{table_name}"

    # Campo primario
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    
    # Campos de datos
    # field_name: Mapped[Type] = mapped_column(ColumnType, properties...)
    
    # Timestamps
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.current_timestamp(),
        server_onupdate=func.current_timestamp(),
        nullable=True
    )
    
    # Relaciones
    # related_items: Mapped[List["RelatedEntity"]] = relationship(back_populates="parent")
```

### Ejemplo Real (User):

```python
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.current_timestamp(),
        server_onupdate=func.current_timestamp(),
        nullable=True
    )

    riot_accounts: Mapped[List["UserRiotAccount"]] = relationship(back_populates="user")
```

---

## 2. Schemas Pydantic

**Ubicación:** `app/schemas/schemas_*.py`

### Convenciones:
- Clase `{Entity}Base`: Campos mínimos sin ID
- Clase `{Entity}Create`: Hereda de `Base`, campos para creación
- Clase `{Entity}Update`: Campos opcionales para actualización
- Clase `{Entity}`: Modelo completo con ID y timestamps
- **Importante:** Agregar `ConfigDict(from_attributes=True)` para que acepte objetos SQLAlchemy

### Template:

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List

class {Entity}Base(BaseModel):
    """Schema base para {entity}"""
    # Campos básicos
    # field_name: type = Field(..., description="...")

class {Entity}Create({Entity}Base):
    """Schema para crear {entity}"""
    pass

class {Entity}Update(BaseModel):
    """Schema para actualizar {entity}"""
    # Todos los campos opcionales
    # field_name: Optional[type] = Field(None, description="...")

class {Entity}({Entity}Base):
    """Schema completo para {entity}"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(..., description="ID")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: Optional[datetime] = Field(None, description="Fecha de actualización")
```

### Ejemplo Real (User):

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional

class UserBase(BaseModel):
    """Schema base para usuario"""
    email: str = Field(..., description="Email del usuario")
    full_name: str = Field(..., description="Nombre completo")

class UserCreate(UserBase):
    """Schema para crear usuario"""
    pass

class UserUpdate(BaseModel):
    """Schema para actualizar usuario"""
    email: Optional[str] = Field(None, description="Nuevo email")
    full_name: Optional[str] = Field(None, description="Nuevo nombre")

class User(UserBase):
    """Schema completo para usuario"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(..., description="ID del usuario")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: Optional[datetime] = Field(None, description="Fecha de actualización")
```

---

## 3. DTOs

**Ubicación:** `app/DTO/DTO_*.py`

### Convenciones:
- DTOs heredan de los schemas correspondientes
- Son principalmente para documentación OpenAPI
- Pueden extenderse con campos adicionales si es necesario
- Un DTO por schema principal

### Template:

```python
from app.schemas import schemas_{entity}

class {Entity}Response(schemas_{entity}.{Entity}):
    """Schema de respuesta para {entity}"""
    pass
```

### Ejemplo Real:

```python
from app.schemas import schemas_user

class UserResponse(schemas_user.User):
    """Schema de respuesta para usuario"""
    pass

class UserRiotAccountResponse(schemas_user.UserRiotAccount):
    """Schema de respuesta para cuenta Riot"""
    pass
```

---

## 4. Interfaz del Repositorio

**Ubicación:** `app/interfaces/{entity}_repository_interface.py`

### Convenciones:
- Heredar de `ABC` (Abstract Base Class)
- Usar `@abstractmethod` para cada operación
- Métodos `async` solo si usamos async
- Métodos estándar: `get_by_id`, `get_all`, `create`, `update`, `delete`, `exists`

### Template:

```python
from abc import ABC, abstractmethod
from typing import Optional, List
from app.schemas import schemas_{entity}

class {Entity}RepositoryInterface(ABC):
    """Interfaz para operaciones del repositorio de {entity}"""

    @abstractmethod
    async def get_{entity_singular}_by_id(
        self, 
        {entity_singular}_id: int
    ) -> Optional[schemas_{entity}.{Entity}Base]:
        """Obtiene {entity} por ID"""
        pass

    @abstractmethod
    async def create_{entity_singular}(
        self,
        # campos necesarios
    ) -> schemas_{entity}.{Entity}:
        """Crea nuevo {entity}"""
        pass

    @abstractmethod
    async def update_{entity_singular}(
        self,
        {entity_singular}_id: int,
        # campos opcionales
    ) -> Optional[schemas_{entity}.{Entity}]:
        """Actualiza {entity}"""
        pass

    @abstractmethod
    async def delete_{entity_singular}(self, {entity_singular}_id: int) -> bool:
        """Elimina {entity}"""
        pass

    @abstractmethod
    async def get_all_{entity}(self, skip: int = 0, limit: int = 100) -> List[schemas_{entity}.{Entity}]:
        """Obtiene todos los {entity}"""
        pass

    @abstractmethod
    async def {entity_singular}_exists(self, {entity_singular}_id: int) -> bool:
        """Verifica si {entity} existe"""
        pass
```

### Ejemplo Real (User):

```python
from abc import ABC, abstractmethod
from typing import Optional, List
from app.schemas import schemas_user

class UserRepositoryInterface(ABC):
    """Interfaz para operaciones del repositorio de usuarios"""

    @abstractmethod
    async def get_user_by_id(self, user_id: int) -> Optional[schemas_user.UserBase]:
        """Obtiene usuario por ID"""
        pass

    @abstractmethod
    async def create_user(self, email: str, full_name: str) -> schemas_user.User:
        """Crea nuevo usuario"""
        pass

    @abstractmethod
    async def update_user(
        self, 
        user_id: int, 
        email: Optional[str] = None,
        full_name: Optional[str] = None
    ) -> Optional[schemas_user.User]:
        """Actualiza usuario"""
        pass

    @abstractmethod
    async def delete_user(self, user_id: int) -> bool:
        """Elimina usuario"""
        pass

    @abstractmethod
    async def get_all_users(self, skip: int = 0, limit: int = 100) -> List[schemas_user.User]:
        """Obtiene todos los usuarios"""
        pass

    @abstractmethod
    async def user_exists(self, user_id: int) -> bool:
        """Verifica si usuario existe"""
        pass
```

---

## 5. CRUD (Repositorio)

**Ubicación:** `app/cruds/crud_*.py`

### Convenciones:
- Implementar la interfaz correspondiente
- Usar `AsyncSession` para operaciones async
- Usar `select()` con `where()` para queries
- `model_validate()` para convertir objetos SQLAlchemy a Pydantic
- `await self.db.commit()` y `await self.db.refresh()` después de mutaciones
- Retornar `None` si no encuentra entidad (excepto delete que retorna bool)

### Template:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from app.models.models_{entity} import {Entity}
from app.interfaces import {entity}_repository_interface
from app.schemas import schemas_{entity}

class {Entity}Repository({entity}_repository_interface.{Entity}RepositoryInterface):
    """Implementación del repositorio de {entity}"""
    
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_{entity_singular}_by_id(
        self, 
        {entity_singular}_id: int
    ) -> Optional[schemas_{entity}.{Entity}]:
        """Obtiene {entity} por ID"""
        result = await self.db.execute(
            select({Entity}).where({Entity}.id == {entity_singular}_id)
        )
        {entity_singular} = result.scalars().first()
        return schemas_{entity}.{Entity}.model_validate({entity_singular}) if {entity_singular} else None

    async def create_{entity_singular}(self, **fields) -> schemas_{entity}.{Entity}:
        """Crea nuevo {entity}"""
        new_{entity_singular} = {Entity}(**fields)
        self.db.add(new_{entity_singular})
        await self.db.commit()
        await self.db.refresh(new_{entity_singular})
        return schemas_{entity}.{Entity}.model_validate(new_{entity_singular})

    async def get_all_{entity}(self, skip: int = 0, limit: int = 100) -> List[schemas_{entity}.{Entity}]:
        """Obtiene todos los {entity} con paginación"""
        result = await self.db.execute(
            select({Entity}).offset(skip).limit(limit)
        )
        items = result.scalars().all()
        return [schemas_{entity}.{Entity}.model_validate(item) for item in items]

    async def delete_{entity_singular}(self, {entity_singular}_id: int) -> bool:
        """Elimina {entity}"""
        result = await self.db.execute(
            select({Entity}).where({Entity}.id == {entity_singular}_id)
        )
        {entity_singular} = result.scalars().first()
        if not {entity_singular}:
            return False
        
        await self.db.delete({entity_singular})
        await self.db.commit()
        return True
```

### Ejemplo Real (User):

```python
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
        """Obtiene usuario por ID"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        return schemas_user.User.model_validate(user) if user else None

    async def create_user(self, email: str, full_name: str) -> schemas_user.User:
        """Crea nuevo usuario"""
        new_user = User(email=email, full_name=full_name)
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        return schemas_user.User.model_validate(new_user)

    async def update_user(
        self, 
        user_id: int, 
        email: Optional[str] = None,
        full_name: Optional[str] = None
    ) -> Optional[schemas_user.User]:
        """Actualiza usuario"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        if not user:
            return None

        if email:
            user.email = email
        if full_name:
            user.full_name = full_name

        await self.db.commit()
        await self.db.refresh(user)
        return schemas_user.User.model_validate(user)

    async def delete_user(self, user_id: int) -> bool:
        """Elimina usuario"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        if not user:
            return False

        await self.db.delete(user)
        await self.db.commit()
        return True

    async def get_all_users(self, skip: int = 0, limit: int = 100) -> List[schemas_user.User]:
        """Obtiene todos los usuarios"""
        result = await self.db.execute(select(User).offset(skip).limit(limit))
        users = result.scalars().all()
        return [schemas_user.User.model_validate(user) for user in users]

    async def user_exists(self, user_id: int) -> bool:
        """Verifica si usuario existe"""
        user = await self.get_user_by_id(user_id)
        return user is not None
```

---

## 6. Servicios

**Ubicación:** `app/services/services_*.py`

### Convenciones:
- Funciones `async` que encapsulan lógica de negocios
- Reciben repositorio como parámetro
- Validan datos antes de operaciones
- Lanzan excepciones personalizadas
- Una función por operación principal

### Template:

```python
from typing import Optional, List
from app.schemas import schemas_{entity}
from app.cruds import crud_{entity}
from app.exceptions import exceptions_utils

async def get_{entity_singular}_by_id(
    {entity_singular}_id: int,
    repository: crud_{entity}.{Entity}Repository
) -> schemas_{entity}.{Entity}:
    """
    Obtiene {entity} por ID
    
    Raises:
        NotFoundException: Si no existe
    """
    {entity_singular} = await repository.get_{entity_singular}_by_id({entity_singular}_id)
    
    if not {entity_singular}:
        raise exceptions_utils.NotFoundException(
            detail=f"{Entity} con ID {{entity_singular}_id} no encontrado"
        )
    
    return {entity_singular}

async def create_{entity_singular}(
    # parámetros necesarios
    repository: crud_{entity}.{Entity}Repository
) -> schemas_{entity}.{Entity}:
    """
    Crea nuevo {entity}
    
    Raises:
        ConflictException: Si ya existe
    """
    # Validar que no existe
    # existing = await repository.get_{entity_singular}_by_email(email)
    # if existing:
    #     raise exceptions_utils.ConflictException(...)
    
    {entity_singular} = await repository.create_{entity_singular}(...)
    return {entity_singular}

async def update_{entity_singular}(
    {entity_singular}_id: int,
    # campos opcionales
    repository: crud_{entity}.{Entity}Repository
) -> schemas_{entity}.{Entity}:
    """
    Actualiza {entity}
    
    Raises:
        NotFoundException: Si no existe
    """
    {entity_singular} = await repository.get_{entity_singular}_by_id({entity_singular}_id)
    
    if not {entity_singular}:
        raise exceptions_utils.NotFoundException(...)
    
    updated = await repository.update_{entity_singular}({entity_singular}_id, ...)
    return updated

async def delete_{entity_singular}(
    {entity_singular}_id: int,
    repository: crud_{entity}.{Entity}Repository
) -> bool:
    """
    Elimina {entity}
    
    Raises:
        NotFoundException: Si no existe
    """
    deleted = await repository.delete_{entity_singular}({entity_singular}_id)
    
    if not deleted:
        raise exceptions_utils.NotFoundException(...)
    
    return deleted

async def get_all_{entity}(
    skip: int = 0,
    limit: int = 100,
    repository: crud_{entity}.{Entity}Repository = None
) -> List[schemas_{entity}.{Entity}]:
    """Obtiene todos los {entity} con paginación"""
    items = await repository.get_all_{entity}(skip=skip, limit=limit)
    return items
```

### Ejemplo Real:

```python
from typing import Optional, List
from app.schemas import schemas_user
from app.cruds import crud_user
from app.exceptions import exceptions_utils

async def get_user_by_id(
    user_id: int,
    user_repository: crud_user.UserRepository
) -> schemas_user.User:
    """Obtiene usuario por ID"""
    user = await user_repository.get_user_by_id(user_id)
    
    if not user:
        raise exceptions_utils.NotFoundException(
            detail=f"Usuario con ID {user_id} no encontrado"
        )
    
    return user

async def create_user(
    email: str,
    full_name: str,
    user_repository: crud_user.UserRepository
) -> schemas_user.User:
    """Crea nuevo usuario"""
    existing = await user_repository.get_user_by_email(email)
    
    if existing:
        raise exceptions_utils.ConflictException(
            detail=f"Usuario con email {email} ya existe"
        )
    
    user = await user_repository.create_user(email=email, full_name=full_name)
    return user
```

---

## 7. Dependencias

**Ubicación:** `app/dependency/dependency_*.py`

### Convenciones:
- Funciones que retornan instancias de repositorio
- Reciben `AsyncSession` del `get_db()`
- Usar `async` si es necesario
- Nombrar: `get_{entity_singular}_repositories`

### Template:

```python
from fastapi import Depends
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.cruds import crud_{entity}

async def get_{entity_singular}_repositories(
    db: AsyncSession = Depends(get_db)
) -> crud_{entity}.{Entity}Repository:
    """Dependencia para obtener el repositorio de {entity}"""
    return crud_{entity}.{Entity}Repository(db=db)
```

### Ejemplo Real:

```python
from fastapi import Depends
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.cruds import crud_user

async def get_user_repositories(
    db: AsyncSession = Depends(get_db)
) -> crud_user.UserRepository:
    """Dependencia para obtener el repositorio de usuarios"""
    return crud_user.UserRepository(db=db)
```

---

## 8. Endpoints

**Ubicación:** `app/endpoints/endpoints_*.py`

### Convenciones:
- Router por entidad principal
- Métodos HTTP estándar: GET, POST, PUT, DELETE
- Usar dependencias para inyectar repositorio
- Incluir respuestas documentadas (404, 409, 400, 500, etc.)
- Usar servicios para lógica de negocios
- Try-except para cada excepción esperada

### Operaciones Estándar:

```python
from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from app.DTO import DTO_{entity}
from app.services import services_{entity}
from app.exceptions import exceptions_utils
from app.dependency import dependency_{entity}
from app.cruds import crud_{entity}
from app.schemas import schemas_{entity}

router = APIRouter()

# GET por ID
@router.get(
    "/{entity_plural}/{{id}}",
    response_model=DTO_{entity}.{Entity}Response,
    responses={404: {"model": exceptions_utils.NotFoundErrorResponse}}
)
async def get_{entity_singular}(
    id: int,
    repository: crud_{entity}.{Entity}Repository = Depends(dependency_{entity}.get_{entity_singular}_repositories)
) -> DTO_{entity}.{Entity}Response:
    try:
        item = await services_{entity}.get_{entity_singular}_by_id(id, repository)
        return DTO_{entity}.{Entity}Response.model_validate(item.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)

# GET todos
@router.get(
    "/{entity_plural}",
    response_model=List[DTO_{entity}.{Entity}Response]
)
async def get_all_{entity}(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    repository: crud_{entity}.{Entity}Repository = Depends(dependency_{entity}.get_{entity_singular}_repositories)
) -> List[DTO_{entity}.{Entity}Response]:
    try:
        items = await services_{entity}.get_all_{entity}(skip, limit, repository)
        return [DTO_{entity}.{Entity}Response.model_validate(i.model_dump()) for i in items]
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)

# POST (crear)
@router.post(
    "/{entity_plural}",
    response_model=DTO_{entity}.{Entity}Response,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": exceptions_utils.ConflictErrorResponse}}
)
async def create_{entity_singular}(
    data: schemas_{entity}.{Entity}Create,
    repository: crud_{entity}.{Entity}Repository = Depends(dependency_{entity}.get_{entity_singular}_repositories)
) -> DTO_{entity}.{Entity}Response:
    try:
        item = await services_{entity}.create_{entity_singular}(..., repository)
        return DTO_{entity}.{Entity}Response.model_validate(item.model_dump())
    except exceptions_utils.ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)

# PUT (actualizar)
@router.put(
    "/{entity_plural}/{{id}}",
    response_model=DTO_{entity}.{Entity}Response,
    responses={404: {"model": exceptions_utils.NotFoundErrorResponse}}
)
async def update_{entity_singular}(
    id: int,
    data: schemas_{entity}.{Entity}Update,
    repository: crud_{entity}.{Entity}Repository = Depends(dependency_{entity}.get_{entity_singular}_repositories)
) -> DTO_{entity}.{Entity}Response:
    try:
        item = await services_{entity}.update_{entity_singular}(id, ..., repository)
        return DTO_{entity}.{Entity}Response.model_validate(item.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)

# DELETE
@router.delete(
    "/{entity_plural}/{{id}}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": exceptions_utils.NotFoundErrorResponse}}
)
async def delete_{entity_singular}(
    id: int,
    repository: crud_{entity}.{Entity}Repository = Depends(dependency_{entity}.get_{entity_singular}_repositories)
):
    try:
        await services_{entity}.delete_{entity_singular}(id, repository)
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
```

### Ejemplo Real (Fragmento):

```python
@router.get(
    "/users",
    response_model=List[DTO_user.UserResponse],
    responses={
        400: {"model": exceptions_utils.BadRequestErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    }
)
async def get_all_users(
    skip: int = Query(0, ge=0, description="Número de registros a saltar"),
    limit: int = Query(100, ge=1, le=1000, description="Número máximo de registros"),
    user_repository: crud_user.UserRepository = Depends(dependency_user.get_user_repositories)
) -> List[DTO_user.UserResponse]:
    try:
        users = await services_user.get_all_users(skip=skip, limit=limit, user_repository=user_repository)
        return [DTO_user.UserResponse.model_validate(user.model_dump()) for user in users]
    except exceptions_utils.BadRequestException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail)
    except exceptions_utils.ServerException as e:
        detail = e.detail
        if e.details and e.details.get("error_detail"):
            detail += f" - {e.details['error_detail']}"
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
```

---

## Patrones de Manejo de Errores

### Sistema de Excepciones

**Ubicación:** `app/exceptions/exceptions_utils.py`

```python
class BaseApiException(Exception):
    """Excepción base"""
    def __init__(self, detail: str, status_code: int, details: Optional[Dict[str, Any]] = None):
        self.detail = detail
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.detail)

class NotFoundException(BaseApiException):
    def __init__(self, detail: str = "Recurso no encontrado", details = None):
        super().__init__(detail, 404, details)

class ConflictException(BaseApiException):
    def __init__(self, detail: str = "Conflicto", details = None):
        super().__init__(detail, 409, details)

class BadRequestException(BaseApiException):
    def __init__(self, detail: str = "Solicitud inválida", details = None):
        super().__init__(detail, 400, details)

class ServerException(BaseApiException):
    def __init__(self, detail: str = "Error del servidor", details = None):
        super().__init__(detail, 500, details)
```

### Manejo en Endpoints

```python
try:
    result = await services.operacion(...)
    return DTOResponse.model_validate(result.model_dump())
except exceptions_utils.NotFoundException as e:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
except exceptions_utils.ConflictException as e:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)
except exceptions_utils.BadRequestException as e:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail)
except exceptions_utils.ServerException as e:
    detail = e.detail
    if e.details and e.details.get("error_detail"):
        detail += f" - {e.details['error_detail']}"
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
```

---

## Flujo Completo - Ejemplo Práctico

### Crear una nueva entidad: "Team" (Equipo)

#### Paso 1: Modelo (`models_teams.py`)

```python
from sqlalchemy import MetaData, Column, BigInteger, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship, mapped_column, Mapped
from typing import List
from app.database import Base
from sqlalchemy.sql import func

class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)
    description: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.current_timestamp(),
        server_onupdate=func.current_timestamp(),
        nullable=True
    )
```

#### Paso 2: Schemas (`schemas_team.py`)

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional

class TeamBase(BaseModel):
    name: str = Field(..., description="Nombre del equipo")
    description: Optional[str] = Field(None, description="Descripción")

class TeamCreate(TeamBase):
    pass

class TeamUpdate(BaseModel):
    name: Optional[str] = Field(None, description="Nuevo nombre")
    description: Optional[str] = Field(None, description="Nueva descripción")

class Team(TeamBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(..., description="ID del equipo")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: Optional[datetime] = Field(None, description="Fecha de actualización")
```

#### Paso 3: DTO (`DTO_team.py`)

```python
from app.schemas import schemas_team

class TeamResponse(schemas_team.Team):
    """Schema de respuesta para equipo"""
    pass
```

#### Paso 4: Interfaz (`team_repository_interface.py`)

```python
from abc import ABC, abstractmethod
from typing import Optional, List
from app.schemas import schemas_team

class TeamRepositoryInterface(ABC):
    @abstractmethod
    async def get_team_by_id(self, team_id: int) -> Optional[schemas_team.TeamBase]:
        pass

    @abstractmethod
    async def create_team(self, name: str, description: Optional[str] = None) -> schemas_team.Team:
        pass

    @abstractmethod
    async def update_team(
        self, 
        team_id: int, 
        name: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[schemas_team.Team]:
        pass

    @abstractmethod
    async def delete_team(self, team_id: int) -> bool:
        pass

    @abstractmethod
    async def get_all_teams(self, skip: int = 0, limit: int = 100) -> List[schemas_team.Team]:
        pass

    @abstractmethod
    async def team_exists(self, team_id: int) -> bool:
        pass
```

#### Paso 5: CRUD (`crud_team.py`)

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from app.models.models_teams import Team
from app.interfaces import team_repository_interface
from app.schemas import schemas_team

class TeamRepository(team_repository_interface.TeamRepositoryInterface):
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_team_by_id(self, team_id: int) -> Optional[schemas_team.Team]:
        result = await self.db.execute(select(Team).where(Team.id == team_id))
        team = result.scalars().first()
        return schemas_team.Team.model_validate(team) if team else None

    async def create_team(self, name: str, description: Optional[str] = None) -> schemas_team.Team:
        new_team = Team(name=name, description=description)
        self.db.add(new_team)
        await self.db.commit()
        await self.db.refresh(new_team)
        return schemas_team.Team.model_validate(new_team)

    async def get_all_teams(self, skip: int = 0, limit: int = 100) -> List[schemas_team.Team]:
        result = await self.db.execute(select(Team).offset(skip).limit(limit))
        teams = result.scalars().all()
        return [schemas_team.Team.model_validate(team) for team in teams]

    # ... resto de métodos
```

#### Paso 6: Servicios (`services_team.py`)

```python
from app.schemas import schemas_team
from app.cruds import crud_team
from app.exceptions import exceptions_utils

async def get_team_by_id(team_id: int, repository: crud_team.TeamRepository) -> schemas_team.Team:
    team = await repository.get_team_by_id(team_id)
    if not team:
        raise exceptions_utils.NotFoundException(f"Equipo con ID {team_id} no encontrado")
    return team

async def create_team(name: str, description: Optional[str], repository: crud_team.TeamRepository) -> schemas_team.Team:
    existing = await repository.get_team_by_name(name)
    if existing:
        raise exceptions_utils.ConflictException(f"Equipo con nombre {name} ya existe")
    return await repository.create_team(name, description)
```

#### Paso 7: Dependencias (`dependency_team.py`)

```python
from fastapi import Depends
from app.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.cruds import crud_team

async def get_team_repositories(db: AsyncSession = Depends(get_db)) -> crud_team.TeamRepository:
    return crud_team.TeamRepository(db=db)
```

#### Paso 8: Endpoints (`endpoints_team.py`)

```python
from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List
from app.DTO import DTO_team
from app.services import services_team
from app.exceptions import exceptions_utils
from app.dependency import dependency_team
from app.cruds import crud_team
from app.schemas import schemas_team

router = APIRouter()

@router.get("/teams/{team_id}", response_model=DTO_team.TeamResponse)
async def get_team(
    team_id: int,
    repository: crud_team.TeamRepository = Depends(dependency_team.get_team_repositories)
) -> DTO_team.TeamResponse:
    try:
        team = await services_team.get_team_by_id(team_id, repository)
        return DTO_team.TeamResponse.model_validate(team.model_dump())
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)

@router.post("/teams", response_model=DTO_team.TeamResponse, status_code=status.HTTP_201_CREATED)
async def create_team(
    data: schemas_team.TeamCreate,
    repository: crud_team.TeamRepository = Depends(dependency_team.get_team_repositories)
) -> DTO_team.TeamResponse:
    try:
        team = await services_team.create_team(data.name, data.description, repository)
        return DTO_team.TeamResponse.model_validate(team.model_dump())
    except exceptions_utils.ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)
```

---

## Checklist para Nueva Entidad

- [ ] Crear modelo SQLAlchemy en `models_*.py`
- [ ] Crear schemas en `schemas_*.py` (Base, Create, Update, Principal)
- [ ] Crear DTO en `DTO_*.py`
- [ ] Crear interfaz en `interfaces/*_repository_interface.py`
- [ ] Crear CRUD en `cruds/crud_*.py`
- [ ] Crear servicios en `services/services_*.py`
- [ ] Crear dependencia en `dependency/dependency_*.py`
- [ ] Crear endpoints en `endpoints/endpoints_*.py`
- [ ] Registrar router en `main.py`
- [ ] Crear migración con Alembic si es necesario
- [ ] Probar endpoints en Swagger UI

---

## Notas Importantes

### Convenciones de Nombres

| Componente | Formato | Ejemplo |
|-----------|---------|---------|
| Modelo | `{Entity}` | `User`, `Team` |
| Schema | `schemas_{entity}` | `schemas_user` |
| DTO | `DTO_{entity}` | `DTO_user` |
| CRUD | `crud_{entity}` | `crud_user` |
| Servicio | `services_{entity}` | `services_user` |
| Dependencia | `dependency_{entity}` | `dependency_user` |
| Endpoint | `endpoints_{entity}` | `endpoints_user` |
| Interfaz | `{entity}_repository_interface` | `user_repository_interface` |

### Best Practices

1. **Siempre usar async/await** para operaciones de BD
2. **Validar antes de operaciones** en servicios
3. **Usar `model_validate()`** con Pydantic v2 para conversiones
4. **Incluir `ConfigDict(from_attributes=True)`** en schemas principales
5. **Documentar endpoints** con descripciones y respuestas esperadas
6. **Usar type hints** en todas las funciones
7. **Separar lógica**: Endpoints → Servicios → Repositorios
8. **Manejo de errores** consistente con excepciones personalizadas

---

## Recursos

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Pydantic v2](https://docs.pydantic.dev/latest/)
- [Proyecto API PANGEA ESPORTS](.)

