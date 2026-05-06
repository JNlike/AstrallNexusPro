"""设备管理 API 路由：提供设备列表、详情、状态查询、注册等接口"""
from fastapi import APIRouter, Depends, Path
from loguru import logger
from cloud.app.services.device_service import DeviceService
from cloud.app.api.deps import get_device_service

router = APIRouter()


@router.get("/")
async def list_devices(
    service: DeviceService = Depends(get_device_service),
):
    """获取所有设备列表"""
    result = service.get_all_devices()
    print("device:",result)
    count = len(result.get("data") or [])
    logger.debug(f"[Device] List devices, count={count}")
    return result


@router.get("/{device_id}")
async def get_device(
    device_id: str = Path(..., description="设备 ID"),
    service: DeviceService = Depends(get_device_service),
):
    """获取单个设备详情"""
    logger.debug(f"[Device] Get device: {device_id}")
    return service.get_device(device_id)


@router.get("/{device_id}/status")
async def get_device_status(
    device_id: str = Path(..., description="设备 ID"),
    service: DeviceService = Depends(get_device_service),
):
    """获取设备实时状态"""
    logger.debug(f"[Device] Get status: {device_id}")
    return service.get_device_status(device_id)


@router.post("/{device_id}/register")
async def register_device(
    device_id: str = Path(..., description="设备 ID"),
    service: DeviceService = Depends(get_device_service),
):
    """注册设备（边缘端连接时调用）"""
    logger.info(f"[Device] Register request: {device_id}")
    return service.register_device(device_id)
