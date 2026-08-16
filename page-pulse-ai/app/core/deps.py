from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, hash_api_key
from app.database import get_db
from app.models.user import User
from app.repositories.user_repository import get_user_by_id, get_user_by_api_key_hash

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User:
    """
    Supports two auth methods, matching how real APIs (Stripe, GitHub)
    work: a short-lived JWT for interactive/browser sessions, or a
    long-lived API key for CLI/CI/integration use.
    """
    if x_api_key:
        user = get_user_by_api_key_hash(db, hash_api_key(x_api_key))
        if user:
            return user
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")

    if token:
        user_id = decode_access_token(token)
        if user_id:
            user = get_user_by_id(db, user_id)
            if user:
                return user
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")


async def get_optional_user(
    token: str | None = Depends(oauth2_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User | None:
    """Used on endpoints that allow anonymous access (e.g. quick anonymous scans)."""
    try:
        return await get_current_user(token, x_api_key, db)
    except HTTPException:
        return None
