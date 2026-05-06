from fastapi import APIRouter
from cloud.app.api.v1 import devices, commands, ingest
from cloud.app.api.hook_router import router as hook_router

# API v1 总路由：聚合设备、指令、数据接入、ZLM 回调等子路由
api_router = APIRouter(prefix="/api/v1")

api_router.include_router(devices.router, prefix="/devices", tags=["devices"])              # 设备管理
api_router.include_router(commands.router, prefix="/devices/{device_id}/command", tags=["commands"])  # 指令下发
api_router.include_router(ingest.router, prefix="/ingest", tags=["ingest"])                  # 数据接入
api_router.include_router(hook_router)  # ZLMediaKit 回调
