"""
检测管理器

协调 YOLO 检测进程和检测结果数据库写入器的生命周期管理。
内部创建消息队列、共享内存、子进程和后台线程，
对外提供 start / shutdown / submit_frame 接口。

架构：
    StreamService → DetectManager → YoloDetectorProcess (子进程)
                                   → DetectionDBWriter  (后台线程)

参考：NVRSE-PRO DetectManager
"""
from __future__ import annotations

import multiprocessing
from multiprocessing import shared_memory
from typing import Optional

import numpy as np
from loguru import logger

from cloud.app.config import settings
from cloud.app.database.db_client import DbClient
from cloud.app.processes.yolo_detector import YoloDetectorProcess, FRAME_SHAPE, FRAME_DTYPE, FRAME_SIZE
from cloud.app.workers.detection_db_writer import DetectionDBWriter


class DetectManager:
    """检测管理器：协调 YOLO 检测进程和 DB 写入线程。

    职责：
        - 创建并管理消息队列、共享内存、停止事件等进程间通信资源
        - 启动 / 停止 YOLO 检测子进程
        - 启动 / 停止检测结果 DB 写入线程
        - 对外提供帧提交接口
    """

    def __init__(self, db_client: DbClient):
        self._db = db_client
        self._input_queue: Optional[multiprocessing.Queue] = None
        self._output_queue: Optional[multiprocessing.Queue] = None
        self._stop_event: Optional[multiprocessing.Event] = None
        self._shm_lock: Optional[multiprocessing.Lock] = None
        self._shm: Optional[shared_memory.SharedMemory] = None
        self._frame_view: Optional[np.ndarray] = None
        self._process: Optional[YoloDetectorProcess] = None
        self._db_writer: Optional[DetectionDBWriter] = None
        self._running = False

    @property
    def running(self) -> bool:
        return self._running

    def start(self) -> None:
        """启动检测管线：创建资源 → 启动子进程 → 启动 DB 写入线程。"""
        if self._running:
            logger.warning("DetectManager already running")
            return

        # 创建进程间通信资源
        self._input_queue = multiprocessing.Queue(maxsize=200)
        self._output_queue = multiprocessing.Queue(maxsize=200)
        self._stop_event = multiprocessing.Event()
        self._shm_lock = multiprocessing.Lock()

        # 创建共享内存
        self._shm = shared_memory.SharedMemory(create=True, size=FRAME_SIZE)
        self._frame_view = np.ndarray(FRAME_SHAPE, dtype=FRAME_DTYPE, buffer=self._shm.buf)

        # 创建并启动 YOLO 检测进程
        self._process = YoloDetectorProcess(
            input_queue=self._input_queue,
            # output_queue=self._output_queue,
            stop_event=self._stop_event,
            shm_lock=self._shm_lock,
        )
        # 传递共享内存名称，子进程在 on_start 中通过名称附加
        self._process._shm_name = self._shm.name
        self._process.start()

        # 创建并启动 DB 写入线程
        # ————暂时取消
        # self._db_writer = DetectionDBWriter(
        #     result_queue=self._output_queue,
        #     db_client=self._db,
        # )
        # self._db_writer.start()

        self._running = True
        logger.info("DetectManager started (YOLO process + DB writer)")

    def shutdown(self) -> None:
        """关闭检测管理器，释放所有资源。

        关闭顺序：
            1. DB 写入线程（先 flush 剩余消息）
            2. YOLO 检测子进程（优雅停止 → 超时强制终止）
            3. 共享内存（close + unlink）
        """
        if not self._running:
            return

        # 1. 停止 DB 写入线程（on_stop 中会 flush 剩余消息）
        if self._db_writer:
            self._db_writer.stop()
            self._db_writer = None

        # 2. 停止 YOLO 检测子进程
        if self._process:
            self._process.stop()
            self._process.join(timeout=5)
            if self._process.is_alive():
                logger.warning("YOLO process did not stop gracefully, terminating...")
                self._process.terminate()
                self._process.join(timeout=3)
            self._process = None

        # 3. 清理共享内存（主进程负责 unlink）
        if self._shm:
            self._shm.close()
            self._shm.unlink()
            self._shm = None
            self._frame_view = None

        self._input_queue = None
        self._output_queue = None
        self._stop_event = None
        self._shm_lock = None
        self._running = False
        logger.info("DetectManager shutdown")

    def submit_frame(self, device_id: str, frame: np.ndarray) -> None:
        """提交一帧进行检测：写入共享内存 → 发送检测指令。

        使用非阻塞方式提交，队列满时丢弃当前帧。
        通过 shm_lock 保护共享内存读写，防止帧撕裂。

        Args:
            device_id: 设备 ID
            frame: BGR 格式帧 (np.ndarray, shape=480x640x3)
        """
        if not self._running or self._frame_view is None:
            return

        # 健康检查：子进程崩溃时丢弃帧并告警
        if not self._process or not self._process.is_alive():
            logger.warning(f"YOLO process not alive, dropping frame for {device_id}")
            return

        # 加锁写入共享内存，防止与子进程读操作竞争
        self._shm_lock.acquire()
        try:
            np.copyto(self._frame_view, frame)
        finally:
            self._shm_lock.release()

        # 非阻塞提交，队列满时丢弃当前帧（保证生产端不阻塞）
        try:
            self._input_queue.put_nowait({"type": "detect", "device_id": device_id})
        except Exception:
            pass

    def stop_pusher(self, device_id: str) -> None:
        """停止指定设备的 RTMP 推流。"""
        if self._running and self._input_queue is not None:
            self._input_queue.put({"type": "stop_pusher", "device_id": device_id})
