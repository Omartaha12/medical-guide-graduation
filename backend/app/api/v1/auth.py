from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.schemas.auth import UserRegister, UserLogin, Token, UserOut
from backend.app.services.auth_service import AuthService, get_current_user
from backend.app.models.entities import User

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(req: UserRegister, db: Session = Depends(get_db)):
    """Registers a new patient account."""
    service = AuthService(db)
    return service.register(req)

@router.post("/login", response_model=Token)
def login(req: UserLogin, db: Session = Depends(get_db)):
    """Authenticates credentials and returns a signed JWT access token."""
    service = AuthService(db)
    return service.login(req)

@router.post("/demo/{role}", response_model=Token)
def login_demo(role: str, db: Session = Depends(get_db)):
    """One-click instant login for Demo Patient or Demo Admin."""
    service = AuthService(db)
    return service.login_demo(role)

@router.get("/me", response_model=UserOut)
def get_current_user_profile(user: User = Depends(get_current_user)):
    """Retrieves authenticated user profile and permissions."""
    return user
