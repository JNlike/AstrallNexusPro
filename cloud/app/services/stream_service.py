"""
流处理服务

接收边缘端上报的图像帧，提交给检测管理器进行 YOLO 检测和推流。
检测和持久化由 DetectManager 内部的子进程和后台线程完成，服务层无需关心。
"""
from __future__ import annotations

import cv2
import numpy as np
from loguru import logger

from cloud.app.core.response import success_response
from cloud.app.managers.detect_manager import DetectManager
from cloud.app.processes.yolo_detector import FRAME_SHAPE


class StreamService:
    """流处理服务：解码图像帧并提交给检测管理器。"""

    def __init__(self, detect_manager: DetectManager):
        self.detect_manager = detect_manager

    async def process_frame(self, device_id: str, frame_bytes: bytes) -> dict:
        """处理单帧图像：解码 → 校验尺寸 → 提交给检测管理器。"""
        try:
            nparr = np.frombuffer(frame_bytes, np.uint8)
            bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if bgr is None:
                return success_response(data={"detections": []})

            # 校验帧尺寸，不匹配时 resize 到期望尺寸
            if bgr.shape != FRAME_SHAPE:
                bgr = cv2.resize(bgr, (FRAME_SHAPE[1], FRAME_SHAPE[0]))

            self.detect_manager.submit_frame(device_id, bgr)
            return success_response(data={"status": "submitted"})
        except Exception as e:
            logger.error(f"Error submitting frame for {device_id}: {e}")
            return success_response(data={"detections": []})

    async def stop_stream(self, device_id: str):
        """停止指定设备的推流。"""
        self.detect_manager.stop_pusher(device_id)
