from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import verify_password, create_access_token
from app.database import get_db
from app.models.user import User
from app.repositories.user_repository import (
    create_user, get_user_by_email, create_api_key_for_user
)
from app.schemas.schemas import UserCreate, UserOut, LoginRequest, TokenResponse, ApiKeyOut

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/signup", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def signup(payload: UserCreate, db: Session = Depends(get_db)):
    if get_user_by_email(db, payload.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = create_user(db, payload.email, payload.password, payload.full_name)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    token = create_access_token(subject=user.id)
    return TokenResponse(access_token=token)


@router.post("/api-keys", response_model=ApiKeyOut)
def create_api_key(
    label: str = "default",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    raw_key = create_api_key_for_user(db, current_user.id, label)
    return ApiKeyOut(api_key=raw_key, label=label)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
