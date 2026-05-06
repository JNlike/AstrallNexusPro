from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class DeviceModel(SQLModel, table=True):
    """设备信息表"""
    __tablename__ = "devices"

    id: Optional[int] = Field(default=None, primary_key=True)  # 自增主键
    device_id: str = Field(index=True, unique=True)             # 设备唯一标识（带索引）
    name: Optional[str] = Field(default=None)                   # 设备名称
    status: str = Field(default="offline")                      # 在线状态
    battery: float = Field(default=0.0)                         # 电池电量
    pose_x: float = Field(default=0.0)                          # X 坐标
    pose_y: float = Field(default=0.0)                          # Y 坐标
    pose_theta: float = Field(default=0.0)                      # 朝向角
    mode: str = Field(default="idle")                           # 工作模式
    created_at: datetime = Field(default_factory=datetime.now)  # 创建时间
    updated_at: datetime = Field(default_factory=datetime.now)  # 更新时间
