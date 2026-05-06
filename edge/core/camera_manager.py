import asyncio
import time
import cv2
import numpy as np
from loguru import logger
from edge.core.config import CameraConfig


class CameraManager:
    """摄像头管理器：负责采集、缩放、JPEG 编码和帧上传"""

    def __init__(self, http_client, device_id: str, config: CameraConfig, robot=None):
        self.http_client = http_client
        self.device_id = device_id
        self.fps = config.fps                      # 目标采集帧率
        self.quality = config.quality                # JPEG 编码质量
        self.target_width = config.target_width      # 缩放目标宽度
        self.target_height = config.target_height    # 缩放目标高度
        self.upload_every = config.upload_every      # 上传频率（每 N 帧上传一次）
        self.robot = robot                           # 机器人控制器（用于获取 SDK 摄像头）
        self._running = False
        self._latest_frame = None                    # 最新原始帧
        self._latest_jpeg = None                     # 最新 JPEG 编码帧
        self._frame_lock = asyncio.Lock()            # 帧读写锁
        self._sdk_camera = None                      # SDK 摄像头实例
        self._frame_counter = 0                      # 帧计数器
        self._start_time = time.time()
        self._stats = {                              # 运行统计
            "captured": 0,   # 已采集帧数
            "uploaded": 0,   # 已上传帧数
            "dropped": 0,    # 丢弃帧数
            "resized": 0,    # 缩放帧数
        }

    def _init_sdk_camera(self):
        """尝试初始化 SDK 摄像头，失败则回退到模拟模式"""
        if self.robot and self.robot.camera:
            self._sdk_camera = self.robot.camera
            logger.info(f"SDK camera initialized for {self.device_id}")
            return True
        logger.warning(f"No SDK camera available for {self.device_id}, using mock SDK mode")
        return False

    async def _capture_loop(self):
        """主采集循环：按配置帧率采集帧并按策略上传"""
        interval = 1.0 / self.fps
        use_sdk = self._init_sdk_camera()
        self._start_time = time.time()

        logger.info(
            f"Camera started: fps={self.fps}, "
            f"target_resolution={self.target_width}x{self.target_height}, "
            f"upload_every={self.upload_every}, "
            f"quality={self.quality}"
        )

        while self._running:
            jpeg = self._capture_and_process(use_sdk)
            if jpeg is not None:
                async with self._frame_lock:
                    self._latest_jpeg = jpeg

                self._frame_counter += 1
                self._stats["captured"] += 1

                if self._should_upload():
                    # 满足上传策略时上传帧到云端
                    if self.http_client:
                        try:
                            await self.http_client.upload_frame(jpeg)
                            self._stats["uploaded"] += 1
                        except Exception:
                            self._stats["dropped"] += 1
                else:
                    self._stats["dropped"] += 1

            await asyncio.sleep(interval)

    def _should_upload(self) -> bool:
        """判断当前帧是否需要上传（基于 upload_every 策略）"""
        return self._frame_counter % self.upload_every == 0

    def _capture_and_process(self, use_sdk: bool) -> bytes:
        """采集一帧并处理：获取原始帧 → 缩放 → JPEG 编码"""
        raw_frame = None

        # 优先从 SDK 摄像头获取帧
        if use_sdk and self._sdk_camera:
            try:
                raw_frame = self._sdk_camera.get_frame()
                if raw_frame is None or raw_frame.size == 0:
                    raw_frame = None
            except Exception:
                raw_frame = None

        if raw_frame is not None:
            bgr = cv2.cvtColor(raw_frame, cv2.COLOR_RGB2BGR)
            resized = self._resize(bgr)
            return self._encode_jpeg(resized)

        # 无法获取真实帧时返回黑色占位帧
        return self._encode_jpeg(np.zeros((self.target_height, self.target_width, 3), dtype=np.uint8))

    def _resize(self, frame: np.ndarray) -> np.ndarray:
        """将帧缩放到目标分辨率"""
        h, w = frame.shape[:2]
        if w != self.target_width or h != self.target_height:
            frame = cv2.resize(
                frame,
                (self.target_width, self.target_height),
                interpolation=cv2.INTER_AREA,
            )
            self._stats["resized"] += 1
        return frame

    def _encode_jpeg(self, frame: np.ndarray) -> bytes:
        """将 BGR 帧编码为 JPEG 字节流"""
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), self.quality]
        _, buffer = cv2.imencode('.jpg', frame, encode_param)
        return buffer.tobytes()

    def get_stats(self) -> dict:
        """获取采集统计信息"""
        return {
            "captured": self._stats["captured"],
            "uploaded": self._stats["uploaded"],
            "dropped": self._stats["dropped"],
            "resized": self._stats["resized"],
            "upload_ratio": f"1/{self.upload_every}",
            "target_resolution": f"{self.target_width}x{self.target_height}",
            "quality": self.quality,
            "effective_upload_fps": round(self.fps / self.upload_every, 1),
        }

    async def get_latest_jpeg_async(self):
        """异步获取最新 JPEG 帧"""
        async with self._frame_lock:
            return self._latest_jpeg

    def get_latest_jpeg(self) -> bytes:
        """同步获取最新 JPEG 帧"""
        return self._latest_jpeg

    async def start(self) -> None:
        """启动采集循环"""
        self._running = True
        await self._capture_loop()

    async def stop(self) -> None:
        """停止采集并打印统计信息"""
        self._running = False
        logger.info(f"Camera stopped. Stats: {self.get_stats()}")
