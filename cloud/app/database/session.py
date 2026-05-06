from sqlmodel import SQLModel, create_engine
from cloud.app.config import settings

_engine = None  # 全局数据库引擎单例


def get_engine():
    """获取数据库引擎（懒初始化，SQLite）"""
    global _engine
    if _engine is None:
        db_path = settings.database.db_path
        _engine = create_engine(f"sqlite:///{db_path}")
    return _engine


def create_tables():
    """创建所有数据库表（如果不存在）"""
    from cloud.app.database.models import DeviceModel, TelemetryModel, DetectionModel
    SQLModel.metadata.create_all(get_engine())


def get_session():
    """获取一个新的数据库会话"""
    from sqlmodel import Session
    return Session(get_engine())
