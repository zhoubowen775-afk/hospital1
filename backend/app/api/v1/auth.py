"""认证：登录、注册、当前用户。"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.models import LoginLog, Patient, User
from app.schemas.auth import RegisterRequest, Token, UserOut

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=Token)
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2 表单登录，兼容 Swagger /docs 的 Authorize。"""
    user = db.query(User).filter(User.username == form.username).first()
    ip = request.client.host if request.client else ""

    if not user or not verify_password(form.password, user.password_hash):
        db.add(LoginLog(
            user_id=user.id if user else None, username=form.username,
            role=user.role if user else "", ip=ip, success=0,
            message="用户名或密码错误",
        ))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误"
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    token = create_access_token(user.id, user.role)
    db.add(LoginLog(
        user_id=user.id, username=user.username, role=user.role,
        ip=ip, success=1, message="登录成功",
    ))
    db.commit()
    return Token(
        access_token=token, role=user.role, user_id=user.id,
        real_name=user.real_name or user.username,
    )


@router.post("/register", response_model=UserOut)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """病人自助注册（仅允许注册 patient 角色）。"""
    if payload.role != "patient":
        raise HTTPException(status_code=403, detail="仅支持注册病人账号")
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role="patient",
        real_name=payload.real_name,
        phone=payload.phone,
    )
    db.add(user)
    db.flush()
    db.add(Patient(user_id=user.id, name=payload.real_name or payload.username,
                   phone=payload.phone))
    db.commit()
    db.refresh(user)
    return user


@router.get("/me", response_model=UserOut)
def me(current: User = Depends(get_current_user)):
    return current
