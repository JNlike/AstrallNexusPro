"""依赖注入模块：为 FastAPI 路由提供各服务和管理器的单例实例。

单例层级：
    Manager（有状态，模块级懒加载） → Service（无状态，每次请求创建）

关闭顺序（按依赖逆序）：
    1. DetectManager — 停止 DB Writer 线程 + YOLO 进程 + 清理共享内存
    2. DbClient — 关闭数据库连接（最后关闭，因为 DB Writer 要先 flush）
"""
from fastapi import Depends
from cloud.app.database.db_client import DbClient
from cloud.app.database.models import DeviceModel
from cloud.app.managers.device_manager import DeviceManager
from cloud.app.managers.command_queue import CommandQueueManager
from cloud.app.managers.detect_manager import DetectManager
from cloud.app.services.device_service import DeviceService
from cloud.app.services.command_service import CommandService
from cloud.app.services.telemetry_service import TelemetryService
from cloud.app.services.stream_service import StreamService
from loguru import logger

from typing import Optional

# ── Manager 单例（有状态组件） ─────────────────────────────────
_db_client: Optional[DbClient] = None
_device_manager: Optional[DeviceManager] = None
_command_queue: Optional[CommandQueueManager] = None
_detect_manager: Optional[DetectManager] = None


def get_db_client() -> DbClient:
    global _db_client
    if _db_client is None:
        _db_client = DbClient()
    return _db_client


def get_device_manager() -> DeviceManager:
    global _device_manager
    if _device_manager is None:
        _device_manager = DeviceManager()
    return _device_manager


def get_command_queue() -> CommandQueueManager:
    global _command_queue
    if _command_queue is None:
        _command_queue = CommandQueueManager()
    return _command_queue


def get_detect_manager() -> DetectManager:
    global _detect_manager
    if _detect_manager is None:
        _detect_manager = DetectManager(db_client=get_db_client())
    return _detect_manager


# ── Service（无状态，依赖 Manager） ────────────────────────────
_device_service: Optional[DeviceService] = None
_command_service: Optional[CommandService] = None
_telemetry_service: Optional[TelemetryService] = None
_stream_service: Optional[StreamService] = None


def get_device_service(
    db_client: DbClient = Depends(get_db_client),
    device_manager: DeviceManager = Depends(get_device_manager),
) -> DeviceService:
    global _device_service
    if _device_service is None:
        _device_service = DeviceService(db_client, device_manager)
    return _device_service


def get_command_service(
    command_queue: CommandQueueManager = Depends(get_command_queue),
) -> CommandService:
    global _command_service
    if _command_service is None:
        _command_service = CommandService(command_queue)
    return _command_service


def get_telemetry_service(
    db_client: DbClient = Depends(get_db_client),
) -> TelemetryService:
    global _telemetry_service
    if _telemetry_service is None:
        _telemetry_service = TelemetryService(db_client)
    return _telemetry_service


def get_stream_service(
    detect_manager: DetectManager = Depends(get_detect_manager),
) -> StreamService:
    global _stream_service
    if _stream_service is None:
        _stream_service = StreamService(detect_manager)
    return _stream_service


# ── 清理 ──────────────────────────────────────────────────────
def _reset_device_statuses():
    """关闭前将所有在线设备状态重置为 offline，避免重启后残留脏数据。"""
    if _db_client:
        try:
            devices = _db_client.get_all(DeviceModel, limit=1000)
            for d in devices:
                if d.status == "online":
                    _db_client.update(DeviceModel, d.id, {"status": "offline"})
            logger.info("All device statuses reset to offline")
        except Exception as e:
            logger.error(f"Failed to reset device statuses: {e}")


def cleanup_all():
    """清理所有管理器资源，在应用关闭时调用。

    按照依赖关系的逆序依次关闭：
    1. DetectManager（先停 DB Writer 线程，再停 YOLO 进程，最后清理共享内存）
    2. 重置数据库中设备状态
    3. DbClient（最后关闭，因为前面可能还需要写库）
    """
    global _db_client, _device_manager, _command_queue, _detect_manager
    global _stream_service, _device_service, _command_service, _telemetry_service

    # 先关闭上层 Manager（DetectManager.shutdown 内部按序停 DB Writer → YOLO 进程 → 共享内存）
    if _detect_manager:
        _detect_manager.shutdown()
        _detect_manager = None

    # 重置数据库设备状态
    _reset_device_statuses()

    # 最后关闭数据库
    if _db_client:
        _db_client.close()
        _db_client = None

    # 清理其余单例引用
    _device_manager = None
    _command_queue = None
    _stream_service = None
    _device_service = None
    _command_service = None
    _telemetry_service = None
