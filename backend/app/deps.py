from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.response import BizException
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise BizException(4010, "unauthorized")

    try:
        user_id = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise BizException(4010, "unauthorized") from exc

    user = db.scalar(select(User).where(User.user_id == user_id))
    if user is None:
        raise BizException(4010, "unauthorized")
    return user
