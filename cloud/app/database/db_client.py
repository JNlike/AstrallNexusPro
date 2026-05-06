from typing import Any, Dict, List, Optional, Type
from sqlmodel import Session, SQLModel, select, func
from sqlalchemy.exc import OperationalError, IntegrityError
from loguru import logger
from cloud.app.database.session import get_session


class DbClient:
    """数据库操作客户端：封装 SQLModel 的 CRUD 操作"""

    def __init__(self):
        self.session = get_session()

    def _ensure_session(self):
        """检查数据库会话是否有效，无效时重新创建"""
        try:
            self.session.execute(select(1))
        except Exception:
            logger.warning("Session in invalid state, recreating")
            self.session.close()
            self.session = get_session()

    def create(self, model: SQLModel) -> SQLModel:
        """创建一条记录"""
        try:
            self._ensure_session()
            self.session.add(model)
            self.session.commit()
            self.session.refresh(model)
            return model
        except (OperationalError, IntegrityError) as e:
            self.session.rollback()
            logger.error(f"DB create error: {e}")
            raise

    def batch_create(self, models: list) -> None:
        """批量创建记录（单次事务提交）"""
        if not models:
            return
        try:
            self._ensure_session()
            self.session.add_all(models)
            self.session.commit()
        except (OperationalError, IntegrityError) as e:
            self.session.rollback()
            logger.error(f"DB batch_create error: {e}")
            raise

    def get(self, model_class: Type[SQLModel], model_id: Any) -> Optional[SQLModel]:
        """根据主键查询单条记录"""
        self._ensure_session()
        return self.session.get(model_class, model_id)

    def get_by_field(self, model_class: Type[SQLModel], field_name: str, value: Any) -> Optional[SQLModel]:
        """根据指定字段查询单条记录"""
        if not hasattr(model_class, field_name):
            raise ValueError(f"Invalid field '{field_name}' for {model_class.__name__}")
        statement = select(model_class).where(getattr(model_class, field_name) == value)
        return self.session.exec(statement).first()

    def get_all(
        self,
        model_class: Type[SQLModel],
        skip: int = 0,
        limit: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SQLModel]:
        """分页查询记录，支持字段过滤"""
        statement = select(model_class).offset(skip).limit(limit)
        if filters:
            for field, value in filters.items():
                if not hasattr(model_class, field):
                    raise ValueError(f"Invalid filter field '{field}' for {model_class.__name__}")
                statement = statement.where(getattr(model_class, field) == value)
        return self.session.exec(statement).all()

    def count(self, model_class: Type[SQLModel], filters: Optional[Dict[str, Any]] = None) -> int:
        """统计记录数，支持字段过滤"""
        statement = select(func.count()).select_from(model_class)
        if filters:
            for field, value in filters.items():
                if not hasattr(model_class, field):
                    raise ValueError(f"Invalid filter field '{field}' for {model_class.__name__}")
                statement = statement.where(getattr(model_class, field) == value)
        return self.session.exec(statement).one()

    def update(self, model_class: Type[SQLModel], model_id: Any, data: Dict[str, Any]) -> Optional[SQLModel]:
        """根据主键更新记录"""
        try:
            self._ensure_session()
            model = self.get(model_class, model_id)
            if model:
                protected_fields = {"id"}  # 保护 id 字段不被修改
                for key, value in data.items():
                    if key not in protected_fields and hasattr(model, key):
                        setattr(model, key, value)
                self.session.commit()
                self.session.refresh(model)
            return model
        except (OperationalError, IntegrityError) as e:
            self.session.rollback()
            logger.error(f"DB update error: {e}")
            raise

    def delete(self, model_class: Type[SQLModel], model_id: Any) -> bool:
        """根据主键删除记录"""
        try:
            self._ensure_session()
            model = self.get(model_class, model_id)
            if model:
                self.session.delete(model)
                self.session.commit()
                return True
            return False
        except (OperationalError, IntegrityError) as e:
            self.session.rollback()
            logger.error(f"DB delete error: {e}")
            raise

    def execute_query(self, statement):
        """执行自定义查询语句"""
        self._ensure_session()
        return self.session.exec(statement).all()

    def close(self):
        """关闭数据库会话"""
        self.session.close()
