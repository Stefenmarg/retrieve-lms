from datetime import timezone
from typing import Optional

from core.database import SessionLocal
from core.jwt import validate_token
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from models.database import AuditLog, User
from passlib.context import CryptContext
from sqlalchemy.orm import Session

# We are putting auto error false in order to not automatically
# return Unauthorised on every request sent. Public endpoints need
# to be accessible without a bearer
security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> User | None:

    # Means user has not logged in / has empty cookies
    if credentials is None:
        return None

    # Get the token and the values it contains
    token = credentials.credentials
    payload = validate_token(token, token_type="access")

    # No / Invalid token thus user is not logged
    if payload is None:
        return None

    # Fetch user from database to check if account is active
    db = SessionLocal()
    try:
        user = db.get(User, int(payload["user_id"]))

        if user is None:
            raise HTTPException(status_code=401, detail="Not authenticated")

        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account disabled")

        return user
    finally:
        db.close()


def require_role(required_role: str):
    def dependency(
        user: User | None = Depends(get_current_user),
        credentials: HTTPAuthorizationCredentials | None = Depends(security),
    ) -> User:
        # Check if user exists and token is valid
        # if not: they should refresh the token
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Wildcard so any authenticated user or an admin
        # is allowed to access that endpoint
        if required_role.lower() == "*" or user.role.lower() == "admin":
            return user

        # Check if it is the role needed
        # if not: let them know with a message
        if user.role.lower() != required_role.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions",
            )

        return user

    return dependency


hash_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    return hash_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return hash_context.verify(password, hashed)


# Automatic generation of a variable length password
def generate_password(length=12) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def audit(
    db_session: Session,
    actor_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    details: dict | None = None,
):
    item = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
    )
    db_session.add(item)
    db_session.commit()
    return item
