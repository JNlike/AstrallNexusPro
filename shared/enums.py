from enum import Enum


class RobotMode(str, Enum):
    """机器人工作模式枚举"""
    Idle = "Idle"                    # 空闲待命
    Init = "Init"                    # 初始化中
    Navigate = "Navigate"            # 导航中
    Inspect = "Inspect"              # 巡检中
    ReturnHome = "ReturnHome"        # 返航中
    Error = "Error"                  # 错误状态
    EmergencyStop = "EmergencyStop"  # 紧急停止


class DeviceStatus(str, Enum):
    """设备在线状态枚举"""
    ONLINE = "online"    # 在线
    OFFLINE = "offline"  # 离线
    ERROR = "error"      # 异常


class CommandType(str, Enum):
    """云端下发指令类型枚举"""
    VELOCITY = "velocity"  # 速度控制
    MODE = "mode"          # 模式切换
    STOP = "stop"          # 停止运动
    GOAL = "goal"          # 导航目标点
    MISSION = "mission"    # 任务（多航点）


class NavStatus(str, Enum):
    """导航状态枚举"""
    Idle = "Idle"        # 空闲
    Running = "Running"  # 导航执行中
    Reached = "Reached"  # 已到达目标
    Blocked = "Blocked"  # 路径被阻塞
    Failed = "Failed"    # 导航失败
