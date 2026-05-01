from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.response import BizException, success
from app.schemas import (
    LoginData,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterData,
    RegisterRequest,
    UserProfile,
)
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/user", tags=["用户"])


def _to_profile(user: User) -> UserProfile:
    return UserProfile(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        preferred_cuisines=user.preferred_cuisines or [],
        preferred_flavors=user.preferred_flavors or [],
        diet_goal=user.diet_goal,
        food_allergies=user.food_allergies or [],
        disliked_ingredients=user.disliked_ingredients or [],
    )


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    exists = db.scalar(select(User).where(User.username == payload.username))
    if exists:
        raise BizException(4000, "username already exists")

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        email=payload.email,
        preferred_cuisines=[],
        preferred_flavors=[],
        diet_goal="无",
        food_allergies=[],
        disliked_ingredients=[],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return success(RegisterData(user_id=user.user_id, username=user.username).model_dump())


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise BizException(4010, "unauthorized")

    token = create_access_token(user.user_id)
    data = LoginData(
        user_id=user.user_id,
        username=user.username,
        access_token=token,
        token_type="Bearer",
        expires_in=settings.JWT_EXPIRES_IN,
    )
    return success(data.model_dump())


@router.get("/profile")
def get_profile(current_user: User = Depends(get_current_user)):
    return success(_to_profile(current_user).model_dump())


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(current_user, field, value)

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return success(_to_profile(current_user).model_dump())
