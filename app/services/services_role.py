from app.cruds import crud_role, crud_user
from app.schemas import schemas_role
from app.exceptions import exceptions_utils


async def assign_role_to_user(
    user_id: int,
    role_name: str,
    role_repository: crud_role.RoleRepository,
    user_repository: crud_user.UserRepository,
) -> schemas_role.UserRoleResponse:
    user = await user_repository.get_user_by_id(user_id)
    if not user:
        raise exceptions_utils.NotFoundException(detail=f"Usuario con ID {user_id} no encontrado")

    role = await role_repository.get_role_by_name(role_name)
    if not role:
        raise exceptions_utils.NotFoundException(detail=f"Rol '{role_name}' no encontrado")

    if await role_repository.user_has_role(user_id, role.id):
        raise exceptions_utils.ConflictException(detail=f"El usuario ya tiene el rol '{role_name}'")

    await role_repository.assign_role(user_id, role.id)

    roles = await role_repository.get_roles_by_user_id(user_id)
    return schemas_role.UserRoleResponse(user_id=user_id, roles=roles)


async def remove_role_from_user(
    user_id: int,
    role_name: str,
    role_repository: crud_role.RoleRepository,
    user_repository: crud_user.UserRepository,
) -> schemas_role.UserRoleResponse:
    user = await user_repository.get_user_by_id(user_id)
    if not user:
        raise exceptions_utils.NotFoundException(detail=f"Usuario con ID {user_id} no encontrado")

    role = await role_repository.get_role_by_name(role_name)
    if not role:
        raise exceptions_utils.NotFoundException(detail=f"Rol '{role_name}' no encontrado")

    removed = await role_repository.remove_role(user_id, role.id)
    if not removed:
        raise exceptions_utils.NotFoundException(detail=f"El usuario no tiene el rol '{role_name}'")

    roles = await role_repository.get_roles_by_user_id(user_id)
    return schemas_role.UserRoleResponse(user_id=user_id, roles=roles)


async def get_user_roles(
    user_id: int,
    role_repository: crud_role.RoleRepository,
    user_repository: crud_user.UserRepository,
) -> schemas_role.UserRoleResponse:
    user = await user_repository.get_user_by_id(user_id)
    if not user:
        raise exceptions_utils.NotFoundException(detail=f"Usuario con ID {user_id} no encontrado")

    roles = await role_repository.get_roles_by_user_id(user_id)
    return schemas_role.UserRoleResponse(user_id=user_id, roles=roles)
