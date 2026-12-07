from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings

oauth2_scheme = HTTPBearer(auto_error=False)


async def validate_token_bearer(
    credential: Annotated[HTTPAuthorizationCredentials | None, Depends(oauth2_scheme)],
) -> None:
    """Validate the configured service token."""
    if credential is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not compare_digest(
        credential.credentials.encode(), settings.AUTH_TOKEN.get_secret_value().encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
