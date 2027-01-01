"""Inscription, connexion, déconnexion et profil."""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, Response, status
from sqlalchemy import func, select

from app.api.deps import SESSION_COOKIE, AppSettings, CurrentUser, DbSession
from app.api.persistence import commit_or_conflict
from app.core.config import Settings
from app.core.security import (
    AttemptLimiter,
    create_session_token,
    hash_password,
    verify_password,
)
from app.models import User
from app.models.enums import UserRole
from app.schemas.auth import (
    LoginRequest,
    PasswordChange,
    ProfileUpdate,
    RegisterRequest,
    UserRead,
)

router = APIRouter(prefix="/auth")

UNIQUE_EMAIL_INDEX = "users_email_unique_active"
WINDOW_SECONDS = 15 * 60
# Par compte : empêche de deviner un mot de passe. Par adresse IP : empêche d'essayer le
# même mot de passe sur beaucoup de comptes.
account_limiter = AttemptLimiter(max_attempts=5, window_seconds=WINDOW_SECONDS)
ip_limiter = AttemptLimiter(max_attempts=50, window_seconds=WINDOW_SECONDS)


def _open_session(response: Response, user: User, settings: Settings) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        create_session_token(user, settings),
        max_age=settings.session_minutes * 60,
        httponly=True,  # Illisible en JavaScript, même si une page est piratée.
        secure=settings.cookie_secure,
        samesite="lax",  # Non envoyé par un formulaire d'un autre site (CSRF).
    )


def _check_attempts(ip: str, account_key: str) -> None:
    if not (ip_limiter.try_acquire(ip) and account_limiter.try_acquire(account_key)):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Trop d'essais. Réessayez dans quelques minutes.",
            headers={"Retry-After": str(WINDOW_SECONDS)},
        )


@router.post("/register", status_code=status.HTTP_201_CREATED, summary="Créer un compte étudiant")
def register(
    data: RegisterRequest, response: Response, db: DbSession, settings: AppSettings
) -> UserRead:
    """Crée le compte et connecte directement l'étudiant."""
    user = User(
        **data.model_dump(exclude={"password"}),
        password_hash=hash_password(data.password),
        role=UserRole.STUDENT,
    )
    db.add(user)
    commit_or_conflict(db, UNIQUE_EMAIL_INDEX, "Cette adresse e-mail est déjà utilisée.")
    db.refresh(user)
    _open_session(response, user, settings)
    return UserRead.model_validate(user)


@router.post("/login", summary="Se connecter")
def login(
    data: LoginRequest, request: Request, response: Response, db: DbSession, settings: AppSettings
) -> UserRead:
    ip = request.client.host if request.client else "inconnue"
    account_key = f"{ip}|{data.email}"
    _check_attempts(ip, account_key)

    user = db.scalar(
        select(User).where(func.lower(User.email) == data.email, User.deleted_at.is_(None))
    )
    if not verify_password(data.password, user) or user is None:
        # Même message si l'adresse est inconnue : on ne révèle pas qui est inscrit.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-mail ou mot de passe incorrect.")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ce compte est désactivé.")

    account_limiter.reset(account_key)
    user.last_login_at = datetime.now(UTC)
    db.commit()
    _open_session(response, user, settings)
    return UserRead.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Se déconnecter")
def logout(response: Response, settings: AppSettings) -> None:
    response.delete_cookie(
        SESSION_COOKIE, httponly=True, secure=settings.cookie_secure, samesite="lax"
    )


@router.get("/me", summary="Consulter mon profil")
def get_profile(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)


@router.patch("/me", summary="Modifier mon profil")
def update_profile(data: ProfileUpdate, db: DbSession, user: CurrentUser) -> UserRead:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    return UserRead.model_validate(user)


@router.post(
    "/password", status_code=status.HTTP_204_NO_CONTENT, summary="Changer mon mot de passe"
)
def change_password(
    data: PasswordChange,
    request: Request,
    response: Response,
    db: DbSession,
    settings: AppSettings,
    user: CurrentUser,
) -> None:
    """Déconnecte tous les autres appareils."""
    ip = request.client.host if request.client else "inconnue"
    account_key = f"password|{user.id}"
    _check_attempts(ip, account_key)
    if not verify_password(data.current_password, user):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Le mot de passe actuel est incorrect.")
    account_limiter.reset(account_key)
    user.password_hash = hash_password(data.new_password)
    db.commit()
    _open_session(response, user, settings)
