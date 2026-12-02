"""Sign up, log in, and "who am I"."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import LevelUnlock, QuizAttempt, User
from app.schemas import AuthResponse, LoginRequest, SignupRequest, UserOut
from app.ratelimit import check_rate_limit, clear_rate_limits
from app.security import create_access_token, hash_password, verify_password
from app.services.progress import current_level

router = APIRouter(prefix="/auth", tags=["auth"])

LOGIN_ATTEMPTS = 8
LOGIN_WINDOW_SECONDS = 300

# A real bcrypt hash of a random string nobody knows. Checked when the email
# does not exist, so that every login attempt costs the same time (see login()).
_DUMMY_HASH = hash_password("not-a-real-account-password")


def user_out(db: Session, user: User) -> UserOut:
    placement_done = db.scalar(
        select(QuizAttempt.id)
        .where(QuizAttempt.user_id == user.id, QuizAttempt.quiz_type == "placement")
        .limit(1)
    ) is not None
    return UserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        is_admin=user.is_admin,
        placement_done=placement_done,
        current_level=current_level(db, user.id),
    )


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = User(name=body.name, email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        # The unique index on users.email rejected a duplicate.
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    db.add(LevelUnlock(user_id=user.id, level=1))  # everyone starts with Level 1 open
    db.commit()
    return AuthResponse(access_token=create_access_token(user.id), user=user_out(db, user))


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    # Brute-force protection: at most 8 attempts per email in 5 minutes.
    limit_key = f"login:{body.email}"
    check_rate_limit(limit_key, limit=LOGIN_ATTEMPTS, window_seconds=LOGIN_WINDOW_SECONDS)

    user = db.scalar(select(User).where(User.email == body.email))
    # Always run one bcrypt check, even when the email is unknown. Otherwise an
    # unknown email would answer much faster than a wrong password, and the
    # response time alone would reveal which emails have accounts.
    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)

    # Same message for "no such user" and "wrong password", for the same reason.
    if user is None or not password_ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")

    clear_rate_limits(limit_key)  # a correct login resets the counter
    return AuthResponse(access_token=create_access_token(user.id), user=user_out(db, user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    return user_out(db, user)
