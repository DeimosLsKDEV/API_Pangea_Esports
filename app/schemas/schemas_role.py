from pydantic import BaseModel, Field, ConfigDict
from typing import List


class RoleBase(BaseModel):
    name: str = Field(..., description="Nombre del rol")


class Role(RoleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="ID del rol")


class UserRoleAssign(BaseModel):
    user_id: int = Field(..., description="ID del usuario")
    role_name: str = Field(..., description="Nombre del rol a asignar")


class UserRoleRemove(BaseModel):
    user_id: int = Field(..., description="ID del usuario")
    role_name: str = Field(..., description="Nombre del rol a quitar")


class UserRoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int = Field(..., description="ID del usuario")
    roles: List[str] = Field(..., description="Lista de roles del usuario")
