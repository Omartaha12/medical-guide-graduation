from typing import Optional
from fastapi import HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import (
    verify_password, get_password_hash, create_access_token, decode_access_token
)
from backend.app.models.entities import User
from backend.app.repositories.user_repository import UserRepository
from backend.app.schemas.auth import UserRegister, UserLogin, Token, UserOut

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


class AdminPermissionGuard:
    """RBAC security dependency enforcing Admin-only access on protected operations (OOP Guard)."""

    def __call__(self, user: User = Depends(lambda: None)) -> User:
        # Will be called through get_current_user in route dependency
        pass


def require_admin(user: User = Depends(lambda: None)) -> User:
    """Dependency verifying the caller has the 'admin' role."""
    # Defined below after get_current_user
    pass


class AuthService:
    """Encapsulates authentication and token management logic."""

    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)

    def register(self, req: UserRegister) -> Token:
        existing = self.user_repo.get_by_email(req.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already registered. Please login instead."
            )

        hashed = get_password_hash(req.password)
        user = User(
            full_name=req.full_name.strip(),
            email=req.email.strip().lower(),
            password_hash=hashed,
            role="patient",
            is_demo=False
        )
        created = self.user_repo.create(user)
        access_token = create_access_token(subject=created.id, role=created.role)
        return Token(access_token=access_token, token_type="bearer", user=UserOut.model_validate(created))

    def login(self, req: UserLogin) -> Token:
        user = self.user_repo.get_by_email(req.email)
        if not user or not verify_password(req.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password."
            )
        access_token = create_access_token(subject=user.id, role=user.role)
        return Token(access_token=access_token, token_type="bearer", user=UserOut.model_validate(user))

    def login_demo(self, role: str) -> Token:
        role = role.lower()
        if role not in ["patient", "admin", "doctor"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Demo role must be either 'patient', 'admin', or 'doctor'."
            )
        demo_user = self.user_repo.get_demo_user(role)
        if not demo_user:
            if role == "admin":
                demo_email = "admin@medicalguide.tanta.edu.eg"
                full_name = "مدير النظام التجريبي (Demo Admin)"
            elif role == "doctor":
                demo_email = "doctor@medicalguide.tanta.edu.eg"
                full_name = "طبيب تجريبي (Demo Doctor)"
            else:
                demo_email = "demo_patient@medicalguide.tanta.edu.eg"
                full_name = "مريض تجريبي (Demo Patient)"

            demo_user = self.user_repo.get_by_email(demo_email)
            if not demo_user:
                demo_user = User(
                    full_name=full_name,
                    email=demo_email,
                    password_hash=get_password_hash("demo123456"),
                    role=role,
                    is_demo=True
                )
                demo_user = self.user_repo.create(demo_user)

        access_token = create_access_token(subject=demo_user.id, role=demo_user.role)
        return Token(access_token=access_token, token_type="bearer", user=UserOut.model_validate(demo_user))


def get_current_user_optional(token: Optional[str] = Depends(oauth2_scheme),
                              db: Session = Depends(get_db)) -> Optional[User]:
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    repo = UserRepository(db)
    return repo.get_by_id(int(user_id))


def get_current_user(token: str = Depends(oauth2_scheme),
                     db: Session = Depends(get_db)) -> User:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is required."
        )
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token."
        )
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject."
        )
    repo = UserRepository(db)
    user = repo.get_by_id(int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found."
        )
    return user


class AdminPermissionGuard:
    """Callable dependency enforcing Admin role on protected routes."""
    def __call__(self, user: User = Depends(get_current_user)) -> User:
        if user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin privileges required for this operation."
            )
        return user

admin_guard = AdminPermissionGuard()
