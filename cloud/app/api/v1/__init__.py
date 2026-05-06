# API v1 版本路由：设备管理、指令下发、数据接入
from .devices import router as devices_router
from .commands import router as commands_router
from .ingest import router as ingest_router
from .router import api_router

__all__ = ["devices_router", "commands_router", "ingest_router", "api_router"]
