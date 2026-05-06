from datetime import datetime
from loguru import logger
from cloud.app.database.db_client import DbClient
from cloud.app.database.models import DeviceModel
from cloud.app.managers.device_manager import DeviceManager
from cloud.app.core.response import success_response, error_response


class DeviceService:
    """设备服务：处理设备注册、状态更新、信息查询等业务逻辑"""

    def __init__(self, db_client: DbClient, device_manager: DeviceManager):
        self.db_client = db_client          # 数据库客户端
        self.device_manager = device_manager  # 设备状态管理器（内存）

    def _build_device_info(self, db_dev) -> dict:
        """合并数据库记录与内存实时状态，构建完整的设备信息"""
        live = self.device_manager.get_device_status(db_dev.device_id)
        online = live.is_online() if live else False
        return {
            "device_id": db_dev.device_id,
            "name": db_dev.name,
            "status": "online" if online else "offline",
            "battery": live.battery if live else db_dev.battery,
            "pose_x": live.pose_x if live else db_dev.pose_x,
            "pose_y": live.pose_y if live else db_dev.pose_y,
            "pose_theta": live.pose_theta if live else db_dev.pose_theta,
            "mode": live.mode if live else db_dev.mode,
        }

    def get_all_devices(self) -> dict:
        """获取所有设备列表（合并数据库和内存状态）"""
        db_devices = self.db_client.get_all(DeviceModel, limit=1000)
        result = [self._build_device_info(d) for d in db_devices]
        logger.debug(f"[DeviceService] get_all_devices: {len(result)} devices")
        return success_response(data=result)

    def get_device(self, device_id: str) -> dict:
        """获取单个设备详情"""
        db_device = self.db_client.get_by_field(DeviceModel, "device_id", device_id)
        if not db_device:
            return error_response(code=404, msg="Device not found")

        info = self._build_device_info(db_device)
        info["created_at"] = db_device.created_at.isoformat() if db_device.created_at else None
        info["updated_at"] = db_device.updated_at.isoformat() if db_device.updated_at else None
        return success_response(data=info)

    def get_device_status(self, device_id: str) -> dict:
        """获取设备实时状态（仅来自内存管理器）"""
        live = self.device_manager.get_device_status(device_id)
        if not live:
            return error_response(code=404, msg="Device not found or offline")

        return success_response(data={
            "device_id": live.device_id,
            "status": "online" if live.is_online() else "offline",
            "battery": live.battery,
            "pose_x": live.pose_x,
            "pose_y": live.pose_y,
            "pose_theta": live.pose_theta,
            "mode": live.mode,
            "imu": live.imu,
            "timestamp": live.last_heartbeat,
        })

    def register_device(self, device_id: str) -> dict:
        """注册设备：数据库中不存在则创建，同时更新内存心跳"""
        db_device = self.db_client.get_by_field(DeviceModel, "device_id", device_id)
        if not db_device:
            device = DeviceModel(
                device_id=device_id,
                name=f"Device {device_id}",
                status="online",
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )
            self.db_client.create(device)
            logger.info(f"[DeviceService] Registered new device: {device_id}")

        self.device_manager.update_heartbeat(device_id)
        return success_response(msg="Device registered")

    def update_device_status(self, device_id: str, status_data: dict) -> dict:
        """更新设备状态：同时更新内存状态和数据库记录"""
        # 更新内存中的实时状态
        self.device_manager.update_status(device_id, status_data)
        logger.debug(f"[DeviceService] Status updated for {device_id}: battery={status_data.get('battery')}, mode={status_data.get('mode')}")

        # 同步更新数据库中的持久化状态
        db_device = self.db_client.get_by_field(DeviceModel, "device_id", device_id)
        if db_device:
            update_data = {
                "status": "online",
                "battery": status_data.get("battery", db_device.battery),
                "pose_x": status_data.get("pose_x", db_device.pose_x),
                "pose_y": status_data.get("pose_y", db_device.pose_y),
                "pose_theta": status_data.get("pose_theta", db_device.pose_theta),
                "mode": status_data.get("mode", db_device.mode),
                "updated_at": datetime.now(),
            }
            self.db_client.update(DeviceModel, db_device.id, update_data)
        else:
            logger.debug(f"[DeviceService] No DB record for {device_id}, skipping DB update")

        return success_response(msg="Status updated")
