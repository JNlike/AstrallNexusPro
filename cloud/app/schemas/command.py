from pydantic import BaseModel, Field
from typing import Optional


class VelocityCommandSchema(BaseModel):
    """速度控制指令模式"""
    type: str = "velocity"
    vx: float = Field(ge=-1.0, le=1.0)       # X 方向线速度 (-1~1 m/s)
    vy: float = Field(ge=-1.0, le=1.0)       # Y 方向线速度 (-1~1 m/s)
    w: float = Field(ge=-3.14, le=3.14)      # 角速度 (-π~π rad/s)


class ModeCommandSchema(BaseModel):
    """模式切换指令模式"""
    type: str = "mode"
    mode: str  # 目标模式名称


class StopCommandSchema(BaseModel):
    """停止指令模式"""
    type: str = "stop"


class CommandSchema(BaseModel):
    """通用指令模式（所有字段的并集）"""
    type: str
    vx: Optional[float] = None
    vy: Optional[float] = None
    w: Optional[float] = None
    mode: Optional[str] = None
