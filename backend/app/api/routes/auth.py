from fastapi import APIRouter, HTTPException, Request, status

from app.api.deps import DB, CurrentUser
from app.core import throttle
from app.core.observability import log_event
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User, UserRole
from app.schemas.auth import CustomerRegister, LoginIn, PasswordChangeIn, RestaurantRegister, TokenOut, UserOut
from app.services.users import (
    create_restaurant_owner,
    email_taken,
    set_allergy_profile,
    user_out,
)
from sqlalchemy import select

router = APIRouter(prefix="/auth", tags=["auth"])


def _token(user: User) -> TokenOut:
    return TokenOut(
        access_token=create_access_token(user.id, user.role.value, user.token_version),
        user=user_out(user),
    )


@router.post("/register/customer", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register_customer(data: CustomerRegister, db: DB) -> TokenOut:
    """Customer sign-up. The allergy profile is required here and is used for every later analysis."""
    if email_taken(db, data.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    user = User(
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        full_name=data.full_name.strip(),
        role=UserRole.customer,
    )
    db.add(user)
    db.flush()
    set_allergy_profile(db, user, data.allergy_profile)
    db.commit()
    db.refresh(user)
    return _token(user)


@router.post("/register/restaurant", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register_restaurant(data: RestaurantRegister, db: DB) -> TokenOut:
    """Restaurant sign-up: creates the owner account, the restaurant and its first branch."""
    if email_taken(db, data.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    user = create_restaurant_owner(db, data)
    db.commit()
    db.refresh(user)
    return _token(user)


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: DB, request: Request) -> TokenOut:
    email = data.email.lower()
    client = request.client.host if request.client else ""
    wait = throttle.locked_for(email, client)
    if wait:
        log_event("auth.login_locked")
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed attempts. Try again later.",
                            headers={"Retry-After": str(wait)})
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or not verify_password(data.password, user.password_hash):
        throttle.record_failure(email, client)
        log_event("auth.login_failed")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    throttle.clear(email, client)
    return _token(user)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    return user_out(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: CurrentUser, db: DB) -> None:
    """Revoke all active JWT sessions for the current user by bumping token_version."""
    user.token_version += 1
    db.commit()
    log_event("auth.logout", role=user.role.value)


@router.post("/change-password", response_model=TokenOut)
def change_password(data: PasswordChangeIn, user: CurrentUser, db: DB) -> TokenOut:
    """Change password, invalidate all prior tokens, and issue a fresh token for this session."""
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Current password is incorrect.")
    user.password_hash = hash_password(data.new_password)
    user.token_version += 1
    db.commit()
    db.refresh(user)
    log_event("auth.password_changed", role=user.role.value)
    return _token(user)
