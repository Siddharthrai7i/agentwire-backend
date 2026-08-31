from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from models import User
from schemas import (TokenResponse, UserLoginRequest, UserRegisterRequest,
                     UserResponse)
from services.auth import (create_access_token, get_current_user,
                           hash_password, verify_password)
from services.database import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(request: UserRegisterRequest, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == request.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already exists")

    # email=request.email
    # full_name=request.full_name
    # role=request.role
    # password=hash_password(request.password)
    user = User(
        email=request.email,
        full_name=request.full_name,
        role=request.role,
        hashed_password=hash_password(request.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user.to_dict()


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login_user(request: UserLoginRequest, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == request.email).first()
    if not db_user or not verify_password(request.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    access_token = create_access_token({"sub": db_user.email, "role": db_user.role})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": db_user.to_dict(),
    }


@router.get("/me", status_code=status.HTTP_200_OK)
def get_user_profile(current_user: User = Depends(get_current_user)):
    return current_user.to_dict()
