"""应用配置：从环境变量 / .env 读取。"""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend 根目录的绝对路径，用于把相对配置路径锚定到固定位置，
# 避免不同启动方式（cd backend / 右键 app/main.py / 双击 bat）当前目录不同，
# 导致 chroma_data、uploads 等被生成到多个地方。
BASE_DIR = Path(__file__).resolve().parent.parent.parent
# .env 的绝对路径（backend/.env），不依赖当前工作目录，
# 这样无论是命令行、右键运行还是双击 bat 启动都能正确读取。
ENV_FILE = BASE_DIR / ".env"


def _abs(path: str) -> str:
    """把相对路径锚定到 backend 根目录，绝对路径原样返回。"""
    p = Path(path)
    return str(p if p.is_absolute() else (BASE_DIR / p))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE), env_file_encoding="utf-8", extra="ignore"
    )

    # 应用
    app_name: str = "AI智慧医疗平台"
    debug: bool = True
    secret_key: str = "dev-secret-key-change-me-in-production-please-32bytes+"
    access_token_expire_minutes: int = 1440
    jwt_algorithm: str = "HS256"

    # 数据库
    db_driver: str = "mysql"  # mysql | sqlite（sqlite 免配置，开箱即用）
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "smart_medical"
    sqlite_path: str = "./smart_medical.db"

    # 跨域
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # AI
    ai_driver: str = "mock"  # mock | dashscope | openai
    dashscope_api_key: str = ""
    qwen_model: str = "qwen-plus"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # 向量库
    vector_driver: str = "memory"  # memory | chroma
    chroma_persist_dir: str = "./chroma_data"

    # 上传
    upload_dir: str = "./uploads"

    @property
    def database_url(self) -> str:
        if self.db_driver == "sqlite":
            return f"sqlite:///{_abs(self.sqlite_path)}"
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def chroma_dir(self) -> str:
        """Chroma 持久化目录的绝对路径（锚定 backend/，全局唯一）。"""
        return _abs(self.chroma_persist_dir)

    @property
    def upload_path(self) -> str:
        """上传目录的绝对路径。"""
        return _abs(self.upload_dir)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
