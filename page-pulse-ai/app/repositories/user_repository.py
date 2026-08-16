from datetime import datetime

from sqlalchemy.orm import Session

from app.core.security import hash_password, generate_api_key
from app.models.user import User, ApiKey


def create_user(db: Session, email: str, password: str, full_name: str | None) -> User:
    user = User(email=email, hashed_password=hash_password(password), full_name=full_name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: str) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def create_api_key_for_user(db: Session, user_id: str, label: str = "default") -> str:
    raw_key, key_hash = generate_api_key()
    db.add(ApiKey(owner_id=user_id, key_hash=key_hash, label=label))
    db.commit()
    return raw_key


def get_user_by_api_key_hash(db: Session, key_hash: str) -> User | None:
    api_key = db.query(ApiKey).filter(ApiKey.key_hash == key_hash, ApiKey.is_active == True).first()  # noqa: E712
    if not api_key:
        return None
    api_key.last_used_at = datetime.utcnow()
    api_key.request_count += 1
    db.commit()
    return api_key.owner
