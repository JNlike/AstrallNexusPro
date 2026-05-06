from typing import List
from loguru import logger
from cloud.app.managers.command_queue import CommandQueueManager
from cloud.app.core.response import success_response, error_response


class CommandService:
    """指令服务：处理云端向边缘端下发指令的业务逻辑"""

    def __init__(self, command_queue: CommandQueueManager):
        self.command_queue = command_queue  # 指令队列管理器

    async def send_command(self, device_id: str, command: dict) -> dict:
        """发送通用指令（入队等待边缘端拉取）"""
        await self.command_queue.enqueue_command(device_id, command)
        logger.info(f"Sent command to {device_id}: {command}")
        return success_response(msg="Command queued")

    async def send_velocity_command(self, device_id: str, vx: float, vy: float, w: float) -> dict:
        """发送速度控制指令"""
        command = {
            "type": "velocity",
            "vx": vx,
            "vy": vy,
            "w": w,
        }
        return await self.send_command(device_id, command)

    async def send_mode_command(self, device_id: str, mode: str) -> dict:
        """发送模式切换指令"""
        command = {
            "type": "mode",
            "mode": mode,
        }
        return await self.send_command(device_id, command)

    async def send_stop_command(self, device_id: str) -> dict:
        """发送紧急停止指令"""
        command = {
            "type": "stop",
        }
        return await self.send_command(device_id, command)

    async def get_pending_commands(self, device_id: str) -> dict:
        """获取并清空该设备的待执行指令队列"""
        commands = await self.command_queue.dequeue_commands(device_id)
        return success_response(data=commands)
