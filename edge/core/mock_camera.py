import os
import time
import cv2
import numpy as np
from loguru import logger

# FFmpeg 解码 H.264 UDP 流的低延迟参数
_H264_FFMPEG_OPTS = (
    "f;h264|analyzeduration;500000|probesize;500000|fflags;nobuffer|flags;low_delay"
)


class MockCamera:
    """模拟 SDK 摄像头，优先读取 UDP 视频流，不可用时生成模拟帧"""

    UDP_SOURCE = "udp://127.0.0.1:6000?fifo_size=5000000&overrun_nonfatal=1"  # UDP 流地址
    MAX_CONSECUTIVE_FAILURES = 15  # 连续读取失败最大次数，超过后触发重连

    def __init__(self, width: int = 640, height: int = 480, source: str = None):
        self.width = width
        self.height = height
        self._cap = None              # OpenCV VideoCapture 实例
        self._start_time = time.time()
        self._frame_idx = 0           # 帧序号
        self._fail_count = 0          # 连续失败计数

        # 尝试打开 UDP 流
        self._open_udp()

        # UDP 流不可用时尝试备用视频源
        if self._cap is None and source:
            self._open_fallback(source)

    def _open_udp(self):
        """打开 UDP H.264 视频流，配置低延迟解码参数"""
        prev = os.environ.get("OPENCV_FFMPEG_CAPTURE_OPTIONS")
        try:
            os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = _H264_FFMPEG_OPTS
            cap_params = [
                cv2.CAP_PROP_HW_ACCELERATION, cv2.VIDEO_ACCELERATION_ANY,
            ]
            cap = cv2.VideoCapture(self.UDP_SOURCE, cv2.CAP_FFMPEG, params=cap_params)
        finally:
            # 恢复原始环境变量
            if prev is not None:
                os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = prev
            else:
                os.environ.pop("OPENCV_FFMPEG_CAPTURE_OPTIONS", None)

        if cap.isOpened():
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 设置最小缓冲区以降低延迟
            self._cap = cap
            self._fail_count = 0
            logger.info(f"[MockCamera] UDP source: {self.UDP_SOURCE}")
        else:
            cap.release()
            logger.info("[MockCamera] UDP not available, using fallback")

    def _open_fallback(self, source: str):
        """打开备用视频源（文件或设备）"""
        cap = cv2.VideoCapture(source)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self._cap = cap
            logger.info(f"[MockCamera] Opened video source: {source}")
        else:
            cap.release()
            logger.info(f"[MockCamera] Cannot open source: {source}, using generated frames")

    def _reconnect(self):
        """释放当前连接并重新尝试连接 UDP 流"""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        logger.info("[MockCamera] Reconnecting to UDP stream...")
        self._open_udp()

    def get_frame(self) -> np.ndarray:
        """获取一帧 RGB 图像，失败时返回模拟帧"""
        if self._cap is not None:
            ret, frame = self._cap.read()
            if ret:
                self._fail_count = 0
                self._frame_idx += 1
                frame = cv2.resize(frame, (self.width, self.height))
                return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # 读取失败时累计失败次数，超过阈值触发重连
            self._fail_count += 1
            if self._fail_count >= self.MAX_CONSECUTIVE_FAILURES:
                logger.warning(
                    f"[MockCamera] {self._fail_count} consecutive failures, reconnecting"
                )
                self._reconnect()

        return self._generate_frame()

    def _generate_frame(self) -> np.ndarray:
        """生成模拟帧：包含网格线、动态人物图案、状态信息和十字准心"""
        h, w = self.height, self.width
        img = np.zeros((h, w, 3), dtype=np.uint8)

        t = time.time() - self._start_time
        self._frame_idx += 1

        # 绘制网格线
        for y in range(0, h, 40):
            img[y, :] = 35
        for x in range(0, w, 40):
            img[:, x] = 35

        # 绘制动态移动的模拟人物 1
        body_color = (160, 130, 100)
        px = int(w * 0.3 + 100 * np.sin(t * 0.5))
        py = int(h * 0.2 + 40 * np.sin(t * 0.3))
        cv2.rectangle(img, (px + 10, py + 30), (px + 50, py + 140), body_color, -1)
        cv2.circle(img, (px + 30, py + 20), 18, (200, 170, 140), -1)

        # 绘制静态模拟人物 2
        p2x, p2y = int(w * 0.65), int(h * 0.25)
        cv2.rectangle(img, (p2x + 8, p2y + 30), (p2x + 47, p2y + 130), body_color, -1)
        cv2.circle(img, (p2x + 27, p2y + 20), 16, (200, 170, 140), -1)

        # 绘制状态信息栏
        cv2.rectangle(img, (0, 0), (w, 26), (0, 0, 0), -1)
        cv2.putText(img, f"MOCK | Frame:{self._frame_idx} | t:{t:.1f}s", (8, 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)

        # 绘制画面中心十字准心
        cx, cy = w // 2, h // 2
        cv2.line(img, (cx - 12, cy), (cx + 12, cy), (255, 0, 0), 1)
        cv2.line(img, (cx, cy - 12), (cx, cy + 12), (255, 0, 0), 1)

        return img

    def release(self):
        """释放视频捕获资源"""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
