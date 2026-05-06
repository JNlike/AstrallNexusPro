from __future__ import annotations


class AppException(Exception):
    """应用层基础异常，携带 HTTP 状态码和错误消息"""
    def __init__(self, code: int = 500, msg: str = "Internal Server Error"):
        self.code = code
        self.msg = msg
        super().__init__(msg)


class NotFoundError(AppException):
    """资源未找到异常 (404)"""
    def __init__(self, resource: str = "Resource", resource_id: int | None = None):
        msg = f"{resource} not found" + (f": {resource_id}" if resource_id else "")
        super().__init__(code=404, msg=msg)


class BusinessError(AppException):
    """业务逻辑异常 (400)"""
    def __init__(self, msg: str = "Business error"):
        super().__init__(code=400, msg=msg)


class DatabaseError(AppException):
    """数据库操作异常 (500)"""
    def __init__(self, msg: str = "Database operation failed"):
        super().__init__(code=500, msg=msg)


class ExternalServiceError(AppException):
    """外部服务调用异常 (502)"""
    def __init__(self, msg: str = "External service call failed"):
        super().__init__(code=502, msg=msg)
