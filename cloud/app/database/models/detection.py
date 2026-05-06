from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class DetectionModel(SQLModel, table=True):
    """目标检测结果表"""
    __tablename__ = "detections"

    id: Optional[int] = Field(default=None, primary_key=True)  # 自增主键
    device_id: str = Field(index=True)                          # 设备唯一标识（带索引）
    timestamp: datetime = Field(default_factory=datetime.now)   # 检测时间
    class_name: str = Field(default="")                         # 目标类别名称
    confidence: float = Field(default=0.0)                      # 置信度
    bbox_x: float = Field(default=0.0)                          # 边界框左上角 X
    bbox_y: float = Field(default=0.0)                          # 边界框左上角 Y
    bbox_w: float = Field(default=0.0)                          # 边界框宽度
    bbox_h: float = Field(default=0.0)                          # 边界框高度
