import asyncio
import time
import httpx
from loguru import logger
from shared.schemas import IMUData, RobotStatus, HeartbeatRequest


class HttpClient:
    """HTTP 客户端：负责边缘端与云端之间的所有 HTTP 通信"""

    def __init__(self, cloud_url: str, device_id: str):
        self.cloud_url = cloud_url    # 云端服务地址
        self.device_id = device_id    # 设备唯一标识
        self.client = None            # httpx 异步客户端实例

    async def connect(self) -> None:
        """建立 HTTP 连接并注册设备到云端"""
        logger.info(f"[HTTP] Connecting to {self.cloud_url} as {self.device_id}")
        self.client = httpx.AsyncClient(base_url=self.cloud_url, timeout=30.0)
        await self._register_device()

    async def _register_device(self) -> None:
        """向云端注册当前设备"""
        try:
            resp = await self.client.post(f"/api/v1/devices/{self.device_id}/register")
            logger.info(f"[HTTP] Register {self.device_id}: {resp.status_code}")
        except Exception as e:
            logger.error(f"[HTTP] Register failed: {e}")

    async def upload_frame(self, frame_bytes: bytes) -> None:
        """上传 JPEG 图像帧到云端"""
        if not self.client:
            return

        try:
            resp = await self.client.post(
                f"/api/v1/ingest/{self.device_id}/frame",
                content=frame_bytes,
                headers={"Content-Type": "image/jpeg"}
            )
            if resp.status_code != 200:
                logger.warning(f"[HTTP] Frame upload failed: {resp.status_code}")
        except Exception as e:
            logger.warning(f"[HTTP] Frame upload error: {e}")

    async def upload_imu(self, imu_data: IMUData) -> None:
        """上传 IMU 惯性测量数据到云端"""
        if not self.client:
            return

        try:
            resp = await self.client.post(
                f"/api/v1/ingest/{self.device_id}/imu",
                json=imu_data.model_dump()
            )
            if resp.status_code != 200:
                logger.warning(f"[HTTP] IMU upload failed: {resp.status_code}")
        except Exception as e:
            logger.warning(f"[HTTP] IMU upload error: {e}")

    async def upload_status(self, status: RobotStatus) -> None:
        """上传机器人完整状态到云端"""
        if not self.client:
            return

        try:
            resp = await self.client.post(
                f"/api/v1/ingest/{self.device_id}/status",
                json=status.model_dump()
            )
            if resp.status_code != 200:
                logger.warning(f"[HTTP] Status upload failed: {resp.status_code}")
        except Exception as e:
            logger.warning(f"[HTTP] Status upload error: {e}")

    async def send_heartbeat(self) -> None:
        """发送心跳包到云端"""
        if not self.client:
            return

        try:
            resp = await self.client.post(
                f"/api/v1/ingest/{self.device_id}/heartbeat",
                json={"device_id": self.device_id, "timestamp": time.time()}
            )
            logger.debug(f"[HTTP] Heartbeat: {resp.status_code}")
        except Exception as e:
            logger.warning(f"[HTTP] Heartbeat failed: {e}")

    async def fetch_commands(self) -> list:
        """从云端拉取待执行的指令队列"""
        if not self.client:
            return []

        try:
            response = await self.client.get(f"/api/v1/ingest/{self.device_id}/commands")
            if response.status_code == 200:
                commands = response.json().get("data", [])
                if commands:
                    logger.info(f"[HTTP] Fetched {len(commands)} command(s) for {self.device_id}")
                return commands
            logger.warning(f"[HTTP] Fetch commands failed: {response.status_code}")
        except Exception as e:
            logger.warning(f"[HTTP] Fetch commands error: {e}")

        return []

    async def close(self) -> None:
        """关闭 HTTP 连接"""
        if self.client:
            logger.info(f"[HTTP] Closing connection for {self.device_id}")
            await self.client.aclose()
