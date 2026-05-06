"""指令下发 API 路由：提供速度控制、模式切换、紧急停止等指令接口"""
from fastapi import APIRouter, Depends, Path, Body
from cloud.app.services.command_service import CommandService
from cloud.app.api.deps import get_command_service
from cloud.app.schemas.command import CommandSchema, VelocityCommandSchema, ModeCommandSchema

router = APIRouter()


@router.post("/")
async def send_command(
    device_id: str = Path(..., description="设备 ID"),
    command: CommandSchema = Body(...),
    service: CommandService = Depends(get_command_service),
):
    """发送通用指令到指定设备"""
    return await service.send_command(device_id, command.dict())


@router.post("/velocity")
async def send_velocity_command(
    device_id: str = Path(..., description="设备 ID"),
    command: VelocityCommandSchema = Body(...),
    service: CommandService = Depends(get_command_service),
):
    """发送速度控制指令"""
    return await service.send_velocity_command(device_id, command.vx, command.vy, command.w)


@router.post("/mode")
async def send_mode_command(
    device_id: str = Path(..., description="设备 ID"),
    command: ModeCommandSchema = Body(...),
    service: CommandService = Depends(get_command_service),
):
    """发送模式切换指令"""
    return await service.send_mode_command(device_id, command.mode)


@router.post("/stop")
async def send_stop_command(
    device_id: str = Path(..., description="设备 ID"),
    service: CommandService = Depends(get_command_service),
):
    """发送紧急停止指令"""
    return await service.send_stop_command(device_id)
