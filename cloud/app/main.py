import platform
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger

from cloud.app.config import settings
from cloud.app.core.exceptions import AppException
from cloud.app.core.logger import setup_logger
from cloud.app.database.session import create_tables

# Windows 平台需要设置多进程启动方式为 spawn
if platform.system() == "Windows":
    import multiprocessing
    multiprocessing.set_start_method("spawn", force=True)


def _ensure_dirs() -> None:
    """确保数据库和日志目录存在"""
    for dir_path in [settings.database.db_path, settings.logging.path]:
        Path(dir_path).parent.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理。

    启动：初始化日志 → 创建目录 → 建表 → 启动 DetectManager
    关闭：按依赖逆序清理所有资源（DetectManager → 设备状态重置 → DB）
    """
    # ── 启动阶段 ──
    setup_logger(settings.logging.level, settings.logging.path)
    _ensure_dirs()
    create_tables()

    from cloud.app.api.deps import get_detect_manager
    get_detect_manager().start()

    logger.info("Application starting up...")

    yield

    # ── 关闭阶段 ──
    logger.info("Application shutting down...")
    from cloud.app.api.deps import cleanup_all
    cleanup_all()
    logger.info("Shutdown complete.")


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用实例"""
    app = FastAPI(
        title="AstrallNexus Cloud",
        description="AstrallNexus 云端服务 API",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.code,
            content={"code": exc.code, "msg": exc.msg, "data": None},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "msg": "Internal Server Error", "data": None},
        )

    # 注册 API 路由
    from cloud.app.api.v1.router import api_router
    app.include_router(api_router)

    # 挂载前端静态文件
    web_dir = Path(__file__).resolve().parent.parent.parent / "web"
    app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("cloud.app.main:app", host=settings.server.host, port=settings.server.port, reload=True)
