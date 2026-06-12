from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .security import decode_token

bearer = HTTPBearer()


async def get_current_user(
    cred: HTTPAuthorizationCredentials = Depends(bearer),
) -> dict:
    user = decode_token(cred.credentials)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")
    return user
