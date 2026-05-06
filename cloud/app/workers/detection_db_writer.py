"""
检测结果数据库写入器

以后台线程方式运行，持续消费 YOLO 检测进程产生的结果消息队列，
将检测结果持久化到数据库。继承 BaseWorker。
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict

from loguru import logger

from cloud.app.core.base_worker import BaseWorker
from cloud.app.database.db_client import DbClient
from cloud.app.database.models import DetectionModel


class DetectionDBWriter(BaseWorker):
    """检测结果数据库写入器。

    从结果队列中读取 YOLO 检测进程输出的检测结果并写入数据库。
    消息格式：{"type": "detections", "device_id": str, "detections": list[dict]}
    """

    def __init__(self, result_queue, db_client: DbClient):
        super().__init__(name="DetectionDBWriter", interval=0.1)
        self._result_queue = result_queue
        self._db = db_client

    def _execute(self) -> None:
        """每轮执行：轮询结果队列，处理所有待消费消息。"""
        while True:
            try:
                data = self._result_queue.get_nowait()
                self._process_result(data)
            except Exception:
                break

    def _process_result(self, data: dict) -> None:
        """根据消息类型分发处理。"""
        msg_type = data.get("type")
        if msg_type == "detections":
            self._handle_detections(data)

    def _handle_detections(self, data: dict) -> None:
        """将检测结果批量写入数据库（单次事务）。"""
        device_id = data["device_id"]
        detections = data.get("detections", [])
        if not detections:
            return

        now = datetime.now()
        records = [
            DetectionModel(
                device_id=device_id,
                timestamp=now,
                class_name=det.get("class_name", ""),
                confidence=det.get("confidence", 0.0),
                bbox_x=det.get("bbox_x", 0.0),
                bbox_y=det.get("bbox_y", 0.0),
                bbox_w=det.get("bbox_w", 0.0),
                bbox_h=det.get("bbox_h", 0.0),
            )
            for det in detections
        ]

        try:
            self._db.batch_create(records)
            self._logger.debug(
                f"Batch saved {len(records)} detections for {device_id}: "
                f"{detections[0].get('class_name')} conf={detections[0].get('confidence', 0):.2f}"
            )
        except Exception as e:
            self._logger.error(f"Failed to batch save detections for {device_id}: {e}")

    def on_stop(self) -> None:
        """停止前处理剩余消息，确保数据不丢失。"""
        while True:
            try:
                data = self._result_queue.get_nowait()
                self._process_result(data)
            except Exception:
                break
        self._logger.info("DetectionDBWriter stopped, all pending results flushed")
