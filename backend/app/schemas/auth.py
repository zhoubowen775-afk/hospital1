"""认证相关 schema。"""
from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str
    role: str | None = None  # 可选：前端选择的角色，用于校验一致性


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int
    real_name: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    role: str = "patient"
    real_name: str = ""
    phone: str = ""


class UserOut(BaseModel):
    id: int
    username: str
    role: str
    real_name: str
    phone: str
    avatar: str
    is_active: bool

    class Config:
        from_attributes = True


class CredentialUpdate(BaseModel):
    """管理员重置某用户的登录账号/密码。两者均可选，按需修改。"""
    username: str | None = None
    password: str | None = None
