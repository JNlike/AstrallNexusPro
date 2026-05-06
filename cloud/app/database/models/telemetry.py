from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class TelemetryModel(SQLModel, table=True):
    """遥测数据表（IMU 惯性测量数据）"""
    __tablename__ = "telemetry"

    id: Optional[int] = Field(default=None, primary_key=True)   # 自增主键
    device_id: str = Field(index=True)                           # 设备唯一标识（带索引）
    timestamp: datetime = Field(default_factory=datetime.now)    # 数据采集时间
    imu_accel_x: float = Field(default=0.0)                     # X 轴加速度
    imu_accel_y: float = Field(default=0.0)                     # Y 轴加速度
    imu_accel_z: float = Field(default=0.0)                     # Z 轴加速度
    imu_gyro_x: float = Field(default=0.0)                      # X 轴角速度
    imu_gyro_y: float = Field(default=0.0)                      # Y 轴角速度
    imu_gyro_z: float = Field(default=0.0)                      # Z 轴角速度
    roll: float = Field(default=0.0)                             # 横滚角
    pitch: float = Field(default=0.0)                            # 俯仰角
    yaw: float = Field(default=0.0)                              # 偏航角
