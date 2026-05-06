from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class IMUSchema(BaseModel):
    """IMU 数据模式（加速度计 + 陀螺仪 + 姿态角）"""
    accel_x: float  # X 轴加速度
    accel_y: float  # Y 轴加速度
    accel_z: float  # Z 轴加速度
    gyro_x: float   # X 轴角速度
    gyro_y: float   # Y 轴角速度
    gyro_z: float   # Z 轴角速度
    roll: float      # 横滚角
    pitch: float     # 俯仰角
    yaw: float       # 偏航角


class TelemetryResponse(BaseModel):
    """遥测数据响应模式（包含数据库字段）"""
    id: int
    device_id: str
    timestamp: datetime
    imu_accel_x: float  # X 轴加速度
    imu_accel_y: float  # Y 轴加速度
    imu_accel_z: float  # Z 轴加速度
    imu_gyro_x: float   # X 轴角速度
    imu_gyro_y: float   # Y 轴角速度
    imu_gyro_z: float   # Z 轴角速度
    roll: float          # 横滚角
    pitch: float         # 俯仰角
    yaw: float           # 偏航角
