from pydantic import BaseModel
from typing import Optional


class IMUData(BaseModel):
    """IMU 惯性测量单元数据（加速度计 + 陀螺仪 + 姿态角）"""
    accel_x: float  # X 轴加速度 (m/s²)
    accel_y: float  # Y 轴加速度 (m/s²)
    accel_z: float  # Z 轴加速度 (m/s²)
    gyro_x: float   # X 轴角速度 (rad/s)
    gyro_y: float   # Y 轴角速度 (rad/s)
    gyro_z: float   # Z 轴角速度 (rad/s)
    roll: float      # 横滚角 (rad)
    pitch: float     # 俯仰角 (rad)
    yaw: float       # 偏航角 (rad)


class RobotStatus(BaseModel):
    """机器人完整状态上报数据"""
    device_id: str              # 设备唯一标识
    timestamp: float            # 时间戳（Unix 秒）
    mode: str                   # 当前工作模式
    battery: float              # 电池电量百分比
    velocity_vx: float          # X 方向线速度 (m/s)
    velocity_vy: float          # Y 方向线速度 (m/s)
    velocity_w: float           # 角速度 (rad/s)
    pose_x: float               # X 坐标位置 (m)
    pose_y: float               # Y 坐标位置 (m)
    pose_theta: float           # 朝向角 (rad)
    imu: Optional[IMUData] = None  # IMU 数据（可选）


class VelocityCommand(BaseModel):
    """速度控制指令（线速度 + 角速度）"""
    vx: float  # X 方向线速度 (m/s)
    vy: float  # Y 方向线速度 (m/s)
    w: float   # 角速度 (rad/s)


class ModeCommand(BaseModel):
    """模式切换指令"""
    mode: str  # 目标模式名称


class Detection(BaseModel):
    """单个目标检测结果"""
    class_name: str   # 目标类别名称
    confidence: float  # 置信度 (0~1)
    bbox_x: float      # 边界框左上角 X 坐标
    bbox_y: float      # 边界框左上角 Y 坐标
    bbox_w: float      # 边界框宽度
    bbox_h: float      # 边界框高度


class HeartbeatRequest(BaseModel):
    """心跳请求（边缘端定时发送）"""
    device_id: str   # 设备唯一标识
    timestamp: float  # 时间戳


class HeartbeatResponse(BaseModel):
    """心跳响应（云端返回）"""
    status: str    # 响应状态
    message: str   # 响应消息
