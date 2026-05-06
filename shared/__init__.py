# 共享模块：提供跨模块（cloud / edge）通用的数据模型和枚举定义
from .schemas import (
    IMUData,            # IMU 惯性测量单元数据
    RobotStatus,        # 机器人状态数据
    VelocityCommand,    # 速度控制指令
    ModeCommand,        # 模式切换指令
    Detection,          # YOLO 目标检测结果
    HeartbeatRequest,   # 心跳请求
    HeartbeatResponse,  # 心跳响应
)
from .enums import RobotMode, DeviceStatus, CommandType, NavStatus

__all__ = [
    "IMUData",
    "RobotStatus",
    "VelocityCommand",
    "ModeCommand",
    "Detection",
    "HeartbeatRequest",
    "HeartbeatResponse",
    "RobotMode",
    "DeviceStatus",
    "CommandType",
    "NavStatus",
]
