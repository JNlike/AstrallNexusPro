"""
YOLO 目标检测进程

在独立子进程中运行 YOLO 推理，通过共享内存接收帧数据，
通过消息队列接收指令和返回检测结果。继承 BaseProcess，
由 DetectManager 管理生命周期。
"""
from __future__ import annotations

import multiprocessing
from multiprocessing import shared_memory
from typing import Optional, Set

import cv2
import numpy as np
from loguru import logger

from cloud.app.config import settings
from cloud.app.core.base_process import BaseProcess

# 共享内存帧参数
FRAME_DTYPE = np.uint8
FRAME_SHAPE = (480, 640, 3)
FRAME_SIZE = int(np.prod(FRAME_SHAPE))


class YoloDetectorProcess(BaseProcess):
    """YOLO 检测进程：在子进程中执行目标检测 + RTMP 推流。

    通信方式：
        - 共享内存：主进程写入帧数据，子进程读取（通过 shm_lock 同步）
        - input_queue：主进程发送指令（detect / stop_pusher）
        - output_queue：子进程返回检测结果

    消息协议：
        输入 {"type": "detect", "device_id": str}
        输入 {"type": "stop_pusher", "device_id": str}
        输出 {"type": "detections", "device_id": str, "detections": list[dict]}
    """

    def __init__(
        self,
        input_queue: Optional[multiprocessing.Queue] = None,
        output_queue: Optional[multiprocessing.Queue] = None,
        stop_event: Optional[multiprocessing.Event] = None,
        shm_lock: Optional[multiprocessing.Lock] = None,
        model_path: Optional[str] = None,
        device: Optional[str] = None,
    ):
        super().__init__(
            input_queue=input_queue,
            output_queue=output_queue,
            stop_event=stop_event,
            name="YOLODetector",
        )
        self._model_path = model_path or settings.yolo.model_path
        self._device = device or settings.yolo.device
        self._shm_lock = shm_lock

        # 子进程内资源（仅在 on_start 中初始化）
        self._model = None
        self._model_loaded = False
        self._ffmpeg_svc = None
        self._active_devices: Set[str] = set()
        self._shm_name: Optional[str] = None
        self._shm: Optional[shared_memory.SharedMemory] = None
        self._frame_buf: Optional[np.ndarray] = None

    # ── 子进程端方法 ──────────────────────────────────────────

    def on_start(self) -> None:
        """子进程启动时：加载 YOLO 模型、附加共享内存、创建 FFmpeg 服务。"""
        from cloud.app.infra.ffmpeg_service import FFmpegService

        # 附加到主进程创建的共享内存
        try:
            self._shm = shared_memory.SharedMemory(name=self._shm_name)
            self._frame_buf = np.ndarray(FRAME_SHAPE, dtype=FRAME_DTYPE, buffer=self._shm.buf)
        except Exception as e:
            logger.error(f"Failed to attach shared memory: {e}")
            self._shm = None
            self._frame_buf = None

        # 加载 YOLO 模型（失败时标记降级模式，不崩溃进程）
        try:
            from ultralytics import YOLO
            self._model = YOLO(self._model_path)
            self._model.to(self._device)
            self._model_loaded = True
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}, running in degraded mode")
            self._model_loaded = False

        self._ffmpeg_svc = FFmpegService()
        self._active_devices = set()

        status = "ready" if self._model_loaded else "degraded (no model)"
        logger.info(f"YOLODetector started [{status}], device={self._device}")

    def _process(self) -> None:
        """每轮循环：从输入队列读取一条消息并处理。"""
        msg = self.receive_message(timeout=0.1)
        if msg is None:
            return

        msg_type = msg.get("type")
        if msg_type == "detect":
            self._handle_detect(msg)
        elif msg_type == "stop_pusher":
            self._handle_stop_pusher(msg)

    def _handle_detect(self, msg: dict) -> None:
        """处理检测请求：推理 → 画框 → 推流 → 发送结果。"""
        device_id = msg["device_id"]

        # 模型未加载或共享内存不可用时，跳过
        if not self._model_loaded or self._frame_buf is None:
            self.send_message({
                "type": "detections",
                "device_id": device_id,
                "detections": [],
            })
            return

        try:
            # 加锁读取共享内存，防止与主进程写操作竞争导致帧撕裂
            if self._shm_lock:
                self._shm_lock.acquire()
            try:
                frame = self._frame_buf.copy()
            finally:
                if self._shm_lock:
                    self._shm_lock.release()

            # YOLO 推理（仅检测 class 0 = person）
            results = self._model(frame, classes=[0], conf=0.25, verbose=False)
            detections = self._build_detections(results)

            # 画检测框
            annotated = self._draw_detections(frame, results)

            # RTMP 推流
            self._push_frame(device_id, annotated)

            # ————暂不发送检测结果到输出队列（DB Writer 未启用）
            # self.send_message({
            #     "type": "detections",
            #     "device_id": device_id,
            #     "detections": detections,
            # })

            # 结构化日志：记录检测目标数量和类别
            if detections:
                classes = [d["class_name"] for d in detections]
                confs = [f"{d['confidence']:.2f}" for d in detections]
                logger.info(
                    f"Detected {len(detections)} targets for {device_id}: "
                    f"{classes} conf=[{', '.join(confs)}]"
                )

        except Exception as e:
            logger.error(f"Detection error for {device_id}: {e}")

    def _handle_stop_pusher(self, msg: dict) -> None:
        """停止指定设备的 RTMP 推流。"""
        device_id = msg["device_id"]
        if self._ffmpeg_svc:
            self._ffmpeg_svc.stop_pusher_sync(device_id)
            self._active_devices.discard(device_id)
            logger.info(f"Stopped FFmpeg pusher for {device_id}")

    def _build_detections(self, results) -> list[dict]:
        """从 YOLO 推理结果中提取检测信息。"""
        detections = []
        for result in results:
            for box in result.boxes:
                detections.append({
                    "class_name": result.names[int(box.cls)],
                    "confidence": float(box.conf),
                    "bbox_x": float(box.xyxy[0][0]),
                    "bbox_y": float(box.xyxy[0][1]),
                    "bbox_w": float(box.xyxy[0][2] - box.xyxy[0][0]),
                    "bbox_h": float(box.xyxy[0][3] - box.xyxy[0][1]),
                })
        return detections

    @staticmethod
    def _draw_detections(frame, results) -> np.ndarray:
        """在帧上绘制检测框和标签。"""
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                class_name = result.names[int(box.cls)]
                confidence = float(box.conf)
                cv2.putText(frame, f"{class_name}: {confidence:.2f}",
                            (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        return frame

    def _push_frame(self, device_id: str, annotated: np.ndarray) -> None:
        """将标注后的帧推流到 RTMP（管理 FFmpeg 推流器生命周期）。"""
        if not self._ffmpeg_svc:
            return

        if not self._ffmpeg_svc.is_pusher_running(device_id):
            if not self._ffmpeg_svc.start_rtmp_pusher_sync(device_id):
                logger.error(f"Failed to start FFmpeg pusher for {device_id}")
                return
            self._active_devices.add(device_id)

        if not self._ffmpeg_svc.write_frame_sync(device_id, annotated.tobytes()):
            logger.warning(f"FFmpeg write failed for {device_id}, restarting next frame")
            self._ffmpeg_svc.stop_pusher_sync(device_id)
            self._active_devices.discard(device_id)

    def on_stop(self) -> None:
        """子进程停止时：清理所有 FFmpeg 推流器和共享内存。"""
        # 清理所有 FFmpeg 推流器
        if self._ffmpeg_svc:
            for device_id in list(self._active_devices):
                try:
                    self._ffmpeg_svc.stop_pusher_sync(device_id)
                except Exception:
                    pass
            self._active_devices.clear()
            self._ffmpeg_svc = None

        # 仅 close，不 unlink（由 DetectManager 负责创建和 unlink）
        if self._shm:
            try:
                self._shm.close()
            except Exception:
                pass
            self._shm = None
            self._frame_buf = None

        logger.info("YOLODetector stopped")
