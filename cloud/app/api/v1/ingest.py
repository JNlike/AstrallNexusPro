"""数据接入 API 路由：接收边缘端上报的图像帧、IMU 数据、状态和心跳"""
from fastapi import APIRouter, Depends, Path, Body
from loguru import logger
from cloud.app.services.device_service import DeviceService
from cloud.app.services.command_service import CommandService
from cloud.app.services.telemetry_service import TelemetryService
from cloud.app.services.stream_service import StreamService
from cloud.app.api.deps import get_device_service, get_command_service, get_telemetry_service, get_stream_service

router = APIRouter()


@router.post("/{device_id}/frame")
async def ingest_frame(
    device_id: str = Path(..., description="设备 ID"),
    frame: bytes = Body(..., media_type="image/jpeg"),
    stream_service: StreamService = Depends(get_stream_service),
):
    """接收并处理图像帧（触发 YOLO 检测和 RTMP 推流）"""
    logger.debug(f"[Ingest] Frame from {device_id}, size={len(frame)} bytes")
    return await stream_service.process_frame(device_id, frame)


@router.post("/{device_id}/imu")
async def ingest_imu(
    device_id: str = Path(..., description="设备 ID"),
    imu_data: dict = Body(...),
    service: TelemetryService = Depends(get_telemetry_service),
):
    """接收并存储 IMU 惯性测量数据"""
    logger.debug(f"[Ingest] IMU from {device_id}: accel=({imu_data.get('accel_x',0):.2f},{imu_data.get('accel_y',0):.2f},{imu_data.get('accel_z',0):.2f})")
    return service.save_imu_data(device_id, imu_data)


@router.post("/{device_id}/status")
async def ingest_status(
    device_id: str = Path(..., description="设备 ID"),
    status_data: dict = Body(...),
    device_service: DeviceService = Depends(get_device_service),
):
    """接收并更新设备状态"""
    logger.debug(f"[Ingest] Status from {device_id}: mode={status_data.get('mode')}, battery={status_data.get('battery')}")
    return device_service.update_device_status(device_id, status_data)


@router.post("/{device_id}/heartbeat")
async def ingest_heartbeat(
    device_id: str = Path(..., description="设备 ID"),
    service: DeviceService = Depends(get_device_service),
):
    """接收心跳包并更新设备在线状态"""
    logger.debug(f"[Ingest] Heartbeat from {device_id}")
    service.update_device_status(device_id, {})
    return {"code": 200, "msg": "success", "data": None}


@router.get("/{device_id}/commands")
async def get_pending_commands(
    device_id: str = Path(..., description="设备 ID"),
    service: CommandService = Depends(get_command_service),
):
    """获取该设备的待执行指令队列（边缘端轮询调用）"""
    return await service.get_pending_commands(device_id)
