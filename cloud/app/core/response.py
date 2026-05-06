from typing import Any, Optional
from pydantic import BaseModel


class SuccessResponse(BaseModel):
    """成功响应模型"""
    code: int = 200          # 状态码
    msg: str = "success"     # 消息
    data: Optional[Any] = None  # 响应数据


class ErrorResponse(BaseModel):
    """错误响应模型"""
    code: int            # 错误码
    msg: str             # 错误消息
    data: Optional[Any] = None


class PaginatedData(BaseModel):
    """分页数据模型"""
    records: list[Any]   # 数据记录列表
    total: int           # 总记录数
    current: int         # 当前页码
    size: int            # 每页大小


def success_response(data: Any = None, msg: str = "success") -> dict:
    """构造成功响应"""
    return {"code": 200, "msg": msg, "data": data}


def error_response(code: int = 500, msg: str = "error") -> dict:
    """构造错误响应"""
    return {"code": code, "msg": msg, "data": None}


def paginated_response(records: list[Any], total: int, current: int, size: int) -> dict:
    """构造分页响应"""
    return success_response(
        data={"records": records, "total": total, "current": current, "size": size}
    )
