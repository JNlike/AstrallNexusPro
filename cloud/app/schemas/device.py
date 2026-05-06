from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class DeviceResponse(BaseModel):
    """设备信息响应模式（完整设备信息）"""
    device_id: str
    name: Optional[str] = None
    status: str               # 在线状态
    battery: float            # 电池电量
    pose_x: float             # X 坐标
    pose_y: float             # Y 坐标
    pose_theta: float         # 朝向角
    mode: str                 # 工作模式
    created_at: datetime      # 创建时间
    updated_at: datetime      # 更新时间


class DeviceStatusResponse(BaseModel):
    """设备实时状态响应模式"""
    device_id: str
    status: str               # 在线状态
    battery: float            # 电池电量
    pose_x: float             # X 坐标
    pose_y: float             # Y 坐标
    pose_theta: float         # 朝向角
    mode: str                 # 工作模式
    imu: Optional[dict] = None  # IMU 数据
    timestamp: float          # 时间戳
