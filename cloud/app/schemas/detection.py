from datetime import datetime
from pydantic import BaseModel


class DetectionSchema(BaseModel):
    """检测结果输入模式"""
    class_name: str       # 目标类别名称
    confidence: float     # 置信度
    bbox_x: float         # 边界框左上角 X
    bbox_y: float         # 边界框左上角 Y
    bbox_w: float         # 边界框宽度
    bbox_h: float         # 边界框高度


class DetectionResponse(BaseModel):
    """检测结果响应模式（包含数据库字段）"""
    id: int
    device_id: str
    timestamp: datetime
    class_name: str
    confidence: float
    bbox_x: float
    bbox_y: float
    bbox_w: float
    bbox_h: float
