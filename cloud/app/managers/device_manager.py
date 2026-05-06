import time
import threading
from typing import Dict, Optional
from loguru import logger


class DeviceState:
    """设备内存状态：存储设备的实时运行数据"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.status = "offline"     # 在线状态
        self.battery = 0.0          # 电池电量
        self.pose_x = 0.0           # X 坐标
        self.pose_y = 0.0           # Y 坐标
        self.pose_theta = 0.0       # 朝向角
        self.mode = "idle"          # 工作模式
        self.last_heartbeat = 0.0   # 最后心跳时间戳
        self.imu = None             # 最新 IMU 数据

    def update_heartbeat(self):
        """更新心跳时间并标记为在线"""
        self.last_heartbeat = time.time()
        self.status = "online"

    def update_status(self, status_data: dict):
        """更新设备状态数据"""
        self.battery = status_data.get("battery", self.battery)
        self.pose_x = status_data.get("pose_x", self.pose_x)
        self.pose_y = status_data.get("pose_y", self.pose_y)
        self.pose_theta = status_data.get("pose_theta", self.pose_theta)
        self.mode = status_data.get("mode", self.mode)
        self.imu = status_data.get("imu")
        self.last_heartbeat = time.time()

    def is_online(self) -> bool:
        """判断设备是否在线（30 秒内有心跳则在线）"""
        return time.time() - self.last_heartbeat < 30


class DeviceManager:
    """设备管理器：在内存中维护所有设备的实时状态"""

    def __init__(self):
        self.devices: Dict[str, DeviceState] = {}  # device_id → DeviceState
        self._lock = threading.Lock()                # 线程安全锁

    def get_or_create_device(self, device_id: str) -> DeviceState:
        """获取设备状态，不存在则自动创建"""
        with self._lock:
            if device_id not in self.devices:
                self.devices[device_id] = DeviceState(device_id)
                logger.info(f"Created device state: {device_id}")
            return self.devices[device_id]

    def update_heartbeat(self, device_id: str) -> None:
        """更新设备心跳"""
        device = self.get_or_create_device(device_id)
        device.update_heartbeat()
        logger.debug(f"Updated heartbeat for device: {device_id}")

    def update_status(self, device_id: str, status_data: dict) -> None:
        """更新设备状态"""
        device = self.get_or_create_device(device_id)
        device.update_status(status_data)
        logger.debug(f"Updated status for device: {device_id}")

    def get_device_status(self, device_id: str) -> Optional[DeviceState]:
        """获取指定设备的实时状态"""
        with self._lock:
            return self.devices.get(device_id)

    def is_online(self, device_id: str) -> bool:
        """判断指定设备是否在线"""
        with self._lock:
            device = self.devices.get(device_id)
        return device.is_online() if device else False

    def get_all_devices(self) -> list:
        """获取所有设备的实时状态列表"""
        with self._lock:
            devices = list(self.devices.items())
        result = []
        for device_id, state in devices:
            result.append({
                "device_id": device_id,
                "status": "online" if state.is_online() else "offline",
                "battery": state.battery,
                "pose_x": state.pose_x,
                "pose_y": state.pose_y,
                "pose_theta": state.pose_theta,
                "mode": state.mode,
            })
        return result
