import asyncio
from loguru import logger
from cloud.app.infra.ffmpeg_service import FFmpegService


class StreamPusherManager:
    """流推流管理器：管理各设备的 RTMP 推流生命周期"""

    def __init__(self, ffmpeg_service: FFmpegService):
        self.ffmpeg_service = ffmpeg_service
        self._pushers = {}  # device_id → 推流状态信息

    async def create_pusher(self, device_id: str) -> bool:
        """为指定设备创建 RTMP 推流"""
        if device_id in self._pushers:
            return True

        success = await self.ffmpeg_service.start_rtmp_pusher(device_id)
        if success:
            self._pushers[device_id] = {"active": True}
            logger.info(f"Created stream pusher for device: {device_id}")
        return success

    async def push_frame(self, device_id: str, frame_bytes: bytes) -> bool:
        """推送一帧数据（推流器不存在时自动创建）"""
        if device_id not in self._pushers:
            await self.create_pusher(device_id)

        return await self.ffmpeg_service.push_frame(device_id, frame_bytes)

    async def stop_pusher(self, device_id: str) -> None:
        """停止并移除指定设备的推流"""
        if device_id in self._pushers:
            await self.ffmpeg_service.stop_pusher(device_id)
            del self._pushers[device_id]
            logger.info(f"Stopped stream pusher for device: {device_id}")

    def is_pusher_active(self, device_id: str) -> bool:
        """检查指定设备的推流器是否活跃"""
        return device_id in self._pushers and self._pushers[device_id]["active"]
