from core.config import settings
from core.database import get_db
from core.exceptions import FeedbackError
from core.jwt import generate_token, validate_token
from core.security import audit, get_current_user, hash_password, verify_password
from fastapi import APIRouter, Depends, Request, Response
from models.database import User, UserRole
from schemas.api import Feedback, TokenOut, UserCreate, UserLogin
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

router = APIRouter(prefix="/auth")

AllowedRegistrationRoles = [role.value for role in UserRole]


# Private function that sets the server side cookie
def _set_refresh_token_cookie(response, refresh_token):
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=not settings.app_debug,
        samesite="strict",
        max_age=settings.jwt_refresh_token_expiration_minutes * 60,
        path="/api/v1/auth",
    )


@router.post("/register", response_model=Feedback, status_code=201)
def Register(payload: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == payload.username.lower()).first():
        raise FeedbackError("Username already registered")

    # Allow users to create roles, just not admin as role. That would be insecure
    if payload.role not in AllowedRegistrationRoles and payload.role != UserRole.ADMIN:
        raise FeedbackError("Invalid role")

    # Save the user and their details
    new_user = User(
        full_name=payload.full_name,
        username=payload.username.lower(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )

    # Write the user to the database, commit the data to the database
    # so no race condition with the unique fields happens
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        raise FeedbackError("Error in registration")

    # Write an audit log message to the db
    audit(
        db,
        actor_id=None,
        action="user create",
        entity_type="user",
        entity_id=new_user.id,
    )

    return Feedback(status="ok", message="Registration successful")


@router.post("/login", response_model=TokenOut)
def Login(payload: UserLogin, response: Response, db: Session = Depends(get_db)):
    # Verify that the user exists and has an active account
    user = (
        db.query(User)
        .filter(User.username == payload.username.lower(), User.is_active == True)
        .first()
    )

    # If the user does not exist or the password is wrong, send a vague message.
    # The less info the bette
    if not user or not verify_password(payload.password, user.hashed_password):
        audit(
            db,
            actor_id=None,
            action="user login failure",
            entity_type="user",
            entity_id=None if not user else user.id,
            details={"reason": "Invalid credentials"},
        )

        raise FeedbackError("Invalid credentials")

    # Get user data that will be part of the token
    claims = dict(user_id=user.id, full_name=user.full_name, role=user.role)

    # Generate the new tokens
    access_token = generate_token(**claims, token_type="access")
    refresh_token = generate_token(**claims, token_type="refresh")

    # Set the refresh token in the serverside
    _set_refresh_token_cookie(response=response, refresh_token=refresh_token)

    # Write an audit log
    audit(
        db,
        actor_id=user.id,
        action="user login",
        entity_type="user",
        entity_id=None,
    )

    return TokenOut(token=access_token)


# Check endpoint that the frontend uses to verify token validity
@router.get("/status", response_model=Feedback)
def status(user: User | None = Depends(get_current_user)):
    if user is None:
        raise FeedbackError("Not authenticated", status_code=401)
    return Feedback(status="ok", message="Authenticated")


@router.post("/refresh", response_model=TokenOut)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    # Get the refresh token from the server-side storage if it is not there
    # looks like the user will need to re-login
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise FeedbackError("Refresh token missing", status_code=401)

    # Try to decode the token if the decode wont work, it is invalid
    # thus the user will need to re-login
    try:
        payload = validate_token(refresh_token, token_type="refresh")
    except Exception:
        raise FeedbackError("Invalid refresh token", status_code=401)

    # If there is no payload the user should login again
    if not payload:
        raise FeedbackError("Invalid refresh token", status_code=401)

    # Get the user if from the token and veirify that:
    # 1 - The user exists
    # 2- The user is active
    # If not, no token created
    user_id = int(payload["user_id"])
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if user is None:
        raise FeedbackError("Invalid user", status_code=401)

    # Get user data that will be part of the token
    claims = dict(user_id=user.id, full_name=user.full_name, role=user.role)

    # Generate the access and refresh tokens with the user data
    access_token = generate_token(**claims, token_type="access")
    new_refresh = generate_token(**claims, token_type="refresh")

    _set_refresh_token_cookie(response=response, refresh_token=new_refresh)
    return TokenOut(token=access_token)


@router.post("/logout", response_model=Feedback)
def logout(
    response: Response,
):
    # Delete the server cookie with the refresh token
    response.delete_cookie(
        key="refresh_token",
        path="/api/v1/auth",
        httponly=True,
        secure=not settings.app_debug,
        samesite="strict",
    )

    return Feedback(status="ok", message="Logged out successfully")
