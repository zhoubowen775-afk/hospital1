"""FastAPI 应用入口。"""
# 允许直接“右键运行”本文件：把 backend/ 目录加入模块搜索路径，
# 否则直接运行 app/main.py 会报 No module named 'app'。
if __name__ == "__main__":
    import os
    import sys

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import Base, engine
import app.models  # noqa: F401  注册所有 ORM 表

# 前端打包产物目录（frontend/dist）。存在则由后端一并托管，实现单进程启动。
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时自动建表（开发便利；生产建议用迁移工具）
    Base.metadata.create_all(bind=engine)
    # 向量索引初始化：
    #  - memory 模式：进程重启即清空，每次都从 DB 切片重建。
    #  - chroma 模式：持久化在磁盘，仅当向量库为空（首次启用/被清空）时才从 DB 重建，
    #    否则直接复用已有索引，避免重复写入。
    from app.core.database import SessionLocal
    from app.services import rag_service
    from app.services.vector_store import get_store

    db = SessionLocal()
    try:
        need_rebuild = True
        if settings.vector_driver == "chroma":
            try:
                need_rebuild = get_store().count() == 0
            except Exception:
                need_rebuild = True
        if need_rebuild:
            n = rag_service.rebuild_index_from_db(db)
            if n:
                print(f"[startup] 已重建向量索引（{settings.vector_driver}），切片数：{n}")
        else:
            print(f"[startup] 复用已有 Chroma 向量索引，向量数：{get_store().count()}")
    except Exception as e:  # 不阻塞启动
        print(f"[startup] 向量索引初始化跳过：{e}")
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    description="AI智慧医疗知识库与辅助诊疗平台 API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/info")
def info():
    return {
        "app": settings.app_name,
        "docs": "/docs",
        "ai_driver": settings.ai_driver,
        "vector_driver": settings.vector_driver,
    }


# ===== 托管前端打包产物（单进程启动）=====
# 若已执行 `npm run build` 生成 frontend/dist，则后端直接提供网页，
# 浏览器访问 http://localhost:8000 即可（无需再单独启动前端）。
if FRONTEND_DIST.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="assets",
    )

    @app.get("/")
    def spa_index():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        """SPA history 路由回退：非 API 路径一律返回 index.html，
        交给前端 Vue Router 处理（如 /patient/home 刷新不 404）。"""
        # /api、/docs 等已被前面更具体的路由匹配，这里只兜底前端路由
        candidate = FRONTEND_DIST / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/")
    def root():
        return {
            "app": settings.app_name,
            "docs": "/docs",
            "hint": "前端未打包。开发模式请单独运行 npm run dev；"
                    "或在 frontend 执行 npm run build 后由本服务托管。",
        }


if __name__ == "__main__":
    # 直接右键运行本文件即可启动后端（等价于 uvicorn app.main:app）
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

