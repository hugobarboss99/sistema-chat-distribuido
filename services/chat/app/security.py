from jose import JWTError, jwt

from .config import settings


def decode_token(token: str) -> dict | None:
    """Valida o JWT emitido pelo serviço de Auth (mesmo segredo compartilhado)."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        return {"id": int(payload["sub"]), "username": payload["username"]}
    except (JWTError, KeyError, ValueError):
        return None
