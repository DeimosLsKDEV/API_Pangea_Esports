from app.schemas import schemas_auth


class TokenResponseDTO(schemas_auth.TokenResponse):
    """DTO de respuesta para el token JWT"""
    pass


class GoogleLoginURLDTO(schemas_auth.GoogleLoginURL):
    """DTO de respuesta para la URL de login de Google"""
    pass


class AuthenticatedUserDTO(schemas_auth.AuthenticatedUser):
    """DTO del usuario autenticado"""
    pass
