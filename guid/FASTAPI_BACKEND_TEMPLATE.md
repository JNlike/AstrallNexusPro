# FastAPI 后台开发模板文档

> 基于 NVRSE-PRO 项目总结，适用于多进程、事件驱动的 Python FastAPI 后台系统开发。

---

## 目录

1. [项目结构](#1-项目结构)
2. [架构总览](#2-架构总览)
3. [配置管理](#3-配置管理)
4. [应用入口与生命周期](#4-应用入口与生命周期)
5. [统一响应格式](#5-统一响应格式)
6. [自定义异常体系](#6-自定义异常体系)
7. [数据模型层 (Model)](#7-数据模型层-model)
8. [数据传输对象 (Schema)](#8-数据传输对象-schema)
9. [依赖注入 (Deps)](#9-依赖注入-deps)
10. [服务层 (Service)](#10-服务层-service)
11. [管理器层 (Manager)](#11-管理器层-manager)
12. [API 路由层](#12-api-路由层)
13. [多进程基类 (BaseProcess)](#13-多进程基类-baseprocess)
14. [后台工作线程 (BaseWorker)](#14-后台工作线程-baseworker)
15. [事件总线 (EventBus)](#15-事件总线-eventbus)
16. [定时任务调度 (Scheduler)](#16-定时任务调度-scheduler)
17. [广播队列 (BroadcastQueue)](#17-广播队列-broadcastqueue)
18. [基础设施服务层 (Infra)](#18-基础设施服务层-infra)
19. [新增业务模块完整流程](#19-新增业务模块完整流程)
20. [技术栈清单](#20-技术栈清单)

---

## 1. 项目结构

```
project-root/
├── app/
│   ├── __init__.py
│   ├── main.py                 # 应用入口 (FastAPI 实例、生命周期、中间件)
│   ├── config.py               # 配置管理 (三级优先级: 环境变量 > YAML > 默认值)
│   │
│   ├── api/                    # API 层 — HTTP 接口
│   │   ├── deps.py             # 依赖注入 (单例管理、Service 工厂)
│   │   ├── hook_router.py      # Webhook 路由 (外部回调)
│   │   └── v1/                 # v1 版本 API
│   │       ├── router.py       # 总路由注册 (汇聚所有子路由)
│   │       ├── cameras.py      # 摄像头 CRUD 接口
│   │       ├── stream.py       # 流管理接口
│   │       ├── record.py       # 录像管理接口
│   │       ├── detect.py       # 检测管理接口
│   │       ├── strategy.py     # 策略管理接口
│   │       ├── system.py       # 系统管理接口
│   │       ├── behavior.py     # 行为分析接口
│   │       ├── stations.py     # 站台管理接口
│   │       └── weekly_reports.py # 周报管理接口
│   │
│   ├── schemas/                # Schema 层 — 请求/响应数据校验 (Pydantic BaseModel)
│   │   ├── camera.py
│   │   ├── detect.py
│   │   ├── record.py
│   │   ├── strategy.py
│   │   ├── behavior.py
│   │   ├── station.py
│   │   └── weekly_report.py
│   │
│   ├── database/               # 数据库层 — ORM 模型与会话管理
│   │   ├── db_client.py        # 通用 CRUD 客户端 (DbClient)
│   │   ├── session.py          # 数据库引擎与会话生成器
│   │   └── models/             # SQLModel 数据模型
│   │       ├── __init__.py     # 统一导出所有模型
│   │       ├── camera.py
│   │       ├── record_segment.py
│   │       ├── motion_event.py
│   │       ├── vlm_result.py
│   │       ├── animal_behavior.py
│   │       ├── station.py
│   │       └── weekly_report.py
│   │
│   ├── services/               # Service 层 — 业务逻辑协调
│   │   ├── camera_service.py
│   │   ├── stream_service.py
│   │   ├── record_service.py
│   │   ├── detect_service.py
│   │   ├── strategy_service.py
│   │   ├── system_service.py
│   │   ├── behavior_service.py
│   │   ├── station_service.py
│   │   └── weekly_report_service.py
│   │
│   ├── managers/               # Manager 层 — 资源/进程生命周期管理
│   │   ├── stream_manager.py
│   │   ├── record_manager.py
│   │   ├── detect_manager.py
│   │   ├── storage_manager.py
│   │   └── strategy_manager.py
│   │
│   ├── processes/              # Process 层 — CPU 密集型独立进程
│   │   ├── motion_detector.py
│   │   ├── sub_stream_decoder.py
│   │   └── vlm_analyzer.py
│   │
│   ├── workers/                # Worker 层 — 后台周期性线程任务
│   │   ├── detect_db_writer.py
│   │   └── storage_clean.py
│   │
│   ├── infra/                  # 基础设施层 — 外部服务封装
│   │   ├── zlm_api_service.py  # ZLMediaKit 流媒体 API
│   │   ├── ffmpeg_service.py   # FFmpeg 视频处理
│   │   └── vlm_service.py      # VLM 视觉语言模型
│   │
│   ├── core/                   # 核心组件 — 通用基础设施
│   │   ├── base_process.py     # 多进程抽象基类
│   │   ├── base_worker.py      # 后台线程抽象基类
│   │   ├── response.py         # 统一响应格式
│   │   ├── exceptions.py       # 自定义异常层次
│   │   ├── event_bus.py        # 发布-订阅事件总线
│   │   ├── broadcast_queue_new.py  # 环形缓冲区广播队列
│   │   ├── scheduler.py        # APScheduler 定时任务
│   │   └── logger.py           # Loguru 日志配置
│   │
│   └── static/                 # 静态文件 (前端页面)
│
├── config.yaml                 # YAML 配置文件
├── requirements.txt            # Python 依赖
└── tests/                      # 测试目录
```

---

## 2. 架构总览

### 分层架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        HTTP Client / Frontend                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP Request
┌──────────────────────────▼──────────────────────────────────────┐
│  API 层 (app/api/v1/)                                           │
│  路由定义、参数校验、依赖注入                                      │
│  职责: 接收请求 → 调用 Service → 返回统一响应                      │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│  Service 层 (app/services/)                                     │
│  业务逻辑协调、数据校验、数据库操作、调用 Manager                    │
│  职责: 验证 → 业务处理 → 返回统一响应字典                           │
└──────────────────────────┬──────────────────────────────────────┘
                           │
           ┌───────────────┼───────────────┐
           │               │               │
┌──────────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
│  Manager 层     │ │  Infra 层   │ │  Database   │
│ (app/managers/) │ │(app/infra/) │ │  (DbClient) │
│ 资源/进程管理    │ │ 外部服务封装 │ │  CRUD 操作   │
└──────────┬──────┘ └─────────────┘ └─────────────┘
           │
   ┌───────┼───────┐
   │       │       │
┌──▼──┐ ┌─▼───┐ ┌▼──────┐
│Proc │ │Worker│ │EventBus│
│进程  │ │线程  │ │事件总线 │
└─────┘ └─────┘ └───────┘
```

### 核心设计原则

| 原则 | 实现方式 |
|------|---------|
| **分层解耦** | API → Service → Manager → Process/Worker，每层只依赖下一层 |
| **依赖注入** | 通过 `deps.py` 统一管理所有依赖，FastAPI `Depends()` 注入 |
| **单例管理** | 有状态组件（Manager、Infra）使用模块级懒加载单例 |
| **无状态服务** | Service 每次请求创建新实例，仅持有 `db_client` 引用 |
| **事件驱动** | EventBus 发布-订阅模式，模块间松耦合通信 |
| **多进程隔离** | CPU 密集任务通过 `BaseProcess` 在独立进程运行，绕过 GIL |
| **统一响应** | 所有接口返回 `{code, msg, data}` 格式 |
| **优雅关闭** | lifespan 中按依赖逆序清理资源 |

---

## 3. 配置管理

### 三级优先级

```
环境变量 > YAML 配置文件 > 代码默认值
```

### 模板代码

```python
# app/config.py
import os
from pathlib import Path
from typing import Optional
import yaml
from pydantic import Field
from pydantic_settings import BaseSettings

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

def _load_yaml_config() -> dict:
    """加载 YAML 配置文件"""
    config_file = os.environ.get("CONFIG_FILE", str(_PROJECT_ROOT / "config.yaml"))
    config_path = Path(config_file)
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}

_yaml_config = _load_yaml_config()


class DatabaseSettings(BaseSettings):
    """子配置类模板：每个配置域一个类"""
    db_type: str = Field(default="sqlite")
    db_path: str = Field(default="./data/app.db")
    # ... 更多字段

    model_config = {"env_prefix": "DB_"}  # 环境变量前缀: DB_DB_TYPE=mysql

    def __init__(self, **kwargs):
        # 将 YAML 配置注入 kwargs（优先级低于环境变量）
        cfg = _yaml_config.get("database", {})
        for key, val in cfg.items():
            kwargs.setdefault(key, val)
        super().__init__(**kwargs)
        self.db_path = str(_PROJECT_ROOT / self.db_path)


class AppSettings(BaseSettings):
    """顶层聚合配置：组合所有子配置"""
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    # ... 其他子配置


# 全局单例，其他模块通过 from app.config import settings 访问
settings = AppSettings()
```

### config.yaml 示例

```yaml
database:
  db_type: sqlite
  db_path: ./data/app.db

storage:
  cache_dir: ./cache
  storage_dir: ./storage
  cache_expire_days: 7

log:
  level: INFO
```

### 使用方式

```python
from app.config import settings

db_path = settings.database.db_path
cache_dir = settings.storage.cache_dir
```

---

## 4. 应用入口与生命周期

```python
# app/main.py
import multiprocessing
import platform
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.config import settings
from app.core.exceptions import AppException
from app.core.logger import setup_logger

# 多进程启动方式（必须在任何 multiprocessing 对象创建之前）
if platform.system() == "Windows":
    multiprocessing.set_start_method("spawn", force=True)
else:
    multiprocessing.set_start_method("forkserver", force=True)


def _ensure_dirs() -> None:
    """确保运行所需目录存在"""
    for dir_path in [settings.storage.cache_dir, settings.storage.storage_dir]:
        Path(dir_path).mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理器"""
    # === 启动阶段 ===
    setup_logger()
    _ensure_dirs()
    logger.info("Application starting up...")

    # 启动定时任务调度器
    from app.core.scheduler import start_scheduler
    start_scheduler()

    yield  # 应用运行中

    # === 关闭阶段（按依赖逆序） ===
    logger.info("Application shutting down...")

    from app.core.scheduler import stop_scheduler
    stop_scheduler()

    from app.api.deps import cleanup_all
    cleanup_all()

    logger.info("Shutdown complete.")


def create_app() -> FastAPI:
    """应用工厂函数"""
    app = FastAPI(
        title="App Name",
        description="App Description",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 业务异常处理器
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.code,
            content={"code": exc.code, "msg": exc.msg, "data": None},
        )

    # 全局异常处理器
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "msg": "Internal Server Error", "data": None},
        )

    # 注册路由
    from app.api.v1.router import api_router
    app.include_router(api_router)

    # 挂载静态文件
    static_dir = Path(__file__).parent / "static"
    if static_dir.is_dir():
        from fastapi.staticfiles import StaticFiles
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
```

---

## 5. 统一响应格式

### 响应结构

所有接口统一返回以下 JSON 格式：

```json
{
    "code": 200,
    "msg": "success",
    "data": { ... }
}
```

分页响应的 `data` 结构：

```json
{
    "code": 200,
    "msg": "success",
    "data": {
        "records": [...],
        "total": 100,
        "current": 1,
        "size": 20
    }
}
```

### 模板代码

```python
# app/core/response.py
from typing import Any, Optional
from pydantic import BaseModel


class SuccessResponse(BaseModel):
    code: int = 200
    msg: str = "success"
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    code: int
    msg: str
    data: Optional[Any] = None


class PaginatedData(BaseModel):
    records: list[Any]
    total: int
    current: int
    size: int


def success_response(data: Any = None, msg: str = "success") -> dict:
    return {"code": 200, "msg": msg, "data": data}


def error_response(code: int = 500, msg: str = "error") -> dict:
    return {"code": code, "msg": msg, "data": None}


def paginated_response(records: list[Any], total: int, current: int, size: int) -> dict:
    return success_response(
        data={"records": records, "total": total, "current": current, "size": size}
    )
```

---

## 6. 自定义异常体系

### 层次结构

```
AppException (基类, code=500)
    ├── NotFoundError (404)
    ├── BusinessError (400)
    ├── DatabaseError (500)
    └── ExternalServiceError (502)
```

### 模板代码

```python
# app/core/exceptions.py
from __future__ import annotations


class AppException(Exception):
    """应用异常基类"""

    def __init__(self, code: int = 500, msg: str = "Internal Server Error"):
        self.code = code
        self.msg = msg
        super().__init__(msg)


class NotFoundError(AppException):
    """资源未找到异常 (404)"""

    def __init__(self, resource: str = "Resource", resource_id: int | None = None):
        msg = f"{resource} not found" + (f": {resource_id}" if resource_id else "")
        super().__init__(code=404, msg=msg)


class DatabaseError(AppException):
    """数据库操作异常"""
    def __init__(self, msg: str = "Database operation failed"):
        super().__init__(code=500, msg=msg)


class ExternalServiceError(AppException):
    """外部服务调用异常 (502)"""
    def __init__(self, msg: str = "External service call failed"):
        super().__init__(code=502, msg=msg)
```

### 使用方式

在 Service 层抛出异常，由全局异常处理器自动捕获并转换为统一响应：

```python
# 在 Service 中
camera = self._db.get(CameraModel, camera_id)
if camera is None:
    raise NotFoundError("Camera", camera_id)
```

---

## 7. 数据模型层 (Model)

使用 **SQLModel**（Pydantic + SQLAlchemy 融合），每个模型对应一张数据库表。

### 模板代码

```python
# app/database/models/example.py
from __future__ import annotations
from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class ExampleModel(SQLModel, table=True):
    """示例数据模型"""

    __tablename__ = "example"

    # 主键，自增
    id: Optional[int] = Field(default=None, primary_key=True)

    # 业务字段
    name: str = Field(index=True)                 # 索引字段
    description: Optional[str] = Field(default=None)
    status: str = Field(default="active")          # 状态枚举字段

    # 外键关联
    parent_id: Optional[int] = Field(default=None, foreign_key="parent.id")

    # 时间字段
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
```

### 统一导出

```python
# app/database/models/__init__.py
from app.database.models.camera import CameraModel
from app.database.models.example import ExampleModel
# ... 其他模型

__all__ = ["CameraModel", "ExampleModel", ...]
```

### 数据库客户端使用

```python
# 通用 CRUD 操作通过 DbClient 执行
db_client.create(model_instance)                     # 创建
db_client.get(ModelClass, id)                        # 按 ID 查询
db_client.get_by_field(ModelClass, "name", value)    # 按字段查询
db_client.get_all(ModelClass, skip=0, limit=20, filters={"status": "active"})  # 列表查询
db_client.count(ModelClass, filters={"status": "active"})                       # 计数
db_client.update(ModelClass, id, {"name": "new_name"})  # 更新
db_client.delete(ModelClass, id)                         # 删除
db_client.execute_query(select_statement)                # 原生 SQL 查询
```

---

## 8. 数据传输对象 (Schema)

使用 **Pydantic BaseModel**，与 Model 分离，专门用于 API 层的请求校验和响应序列化。

### 三种 Schema 模式

```python
# app/schemas/example.py
from __future__ import annotations
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


# ── 1. 创建请求 Schema ──────────────────────────────────────
class ExampleCreate(BaseModel):
    """创建请求体：必填字段"""
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None


# ── 2. 更新请求 Schema ──────────────────────────────────────
class ExampleUpdate(BaseModel):
    """更新请求体：所有字段可选（部分更新）"""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


# ── 3. 响应 Schema ──────────────────────────────────────────
class ExampleResponse(BaseModel):
    """响应数据：包含完整信息"""
    id: int
    name: str
    description: Optional[str] = None
    status: str
    parent_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}  # 支持从 ORM 模型直接转换


class ExampleListResponse(BaseModel):
    """分页列表响应"""
    records: List[ExampleResponse]
    total: int
    current: int
    size: int
```

### Model → Response 转换

```python
# 单个对象
response_data = ExampleResponse.model_validate(db_model).model_dump()

# 列表
records = [ExampleResponse.model_validate(item).model_dump() for item in db_models]
```

---

## 9. 依赖注入 (Deps)

### 设计原则

| 组件类型 | 注入方式 | 生命周期 |
|---------|---------|---------|
| **Infra 服务** (DB、HTTP 客户端) | 模块级单例 | 应用级 |
| **Manager** (有状态，管理进程/线程) | 模块级单例 | 应用级 |
| **Service** (无状态业务逻辑) | 每次请求新建 | 请求级 |
| **DB Session** | yield 生成器 | 请求级 |

### 模板代码

```python
# app/api/deps.py
from __future__ import annotations
from typing import Generator
from loguru import logger
from sqlmodel import Session

from app.database.db_client import DbClient
from app.database.session import get_engine
# ... 其他导入


# ==================== 模块级单例缓存 ====================
_db_client: DbClient | None = None
_some_manager: SomeManager | None = None


# ==================== 基础设施单例 ====================
def get_db_client() -> DbClient:
    """数据库客户端单例（懒加载）"""
    global _db_client
    if _db_client is None:
        _db_client = DbClient(get_engine())
        _db_client.init_db()
    return _db_client


def get_db_session() -> Generator[Session, None, None]:
    """数据库会话生成器（请求级，用完自动关闭）"""
    from app.database.session import get_session
    yield from get_session()


def get_some_infra_service() -> SomeInfraService:
    """基础设施服务单例"""
    global _some_service
    if _some_service is None:
        _some_service = SomeInfraService()
    return _some_service


# ==================== Manager 单例 ====================
def get_some_manager() -> SomeManager:
    """管理器单例（有状态，管理子进程/线程）"""
    global _some_manager
    if _some_manager is None:
        _some_manager = SomeManager(
            infra_service=get_some_infra_service(),
            db_client=get_db_client(),
        )
    return _some_manager


# ==================== Service 工厂（每次新建） ====================
def get_example_service() -> ExampleService:
    """Service 实例（无状态，每次请求新建）"""
    return ExampleService(get_db_client())


# ==================== 生命周期管理 ====================
def cleanup_all() -> None:
    """应用关闭时按依赖逆序清理"""
    global _some_manager
    if _some_manager:
        _some_manager.shutdown()
```

---

## 10. 服务层 (Service)

### 职责

- 接收 API 层请求，执行业务逻辑
- 调用 DbClient 进行数据库操作
- 调用 Manager 控制有状态资源
- 返回统一响应字典
- 抛出自定义异常

### 模板代码

```python
# app/services/example_service.py
from __future__ import annotations
from datetime import datetime
from typing import Optional
from loguru import logger

from app.core.exceptions import NotFoundError, DatabaseError
from app.core.response import success_response, paginated_response
from app.database.db_client import DbClient
from app.database.models.example import ExampleModel
from app.schemas.example import (
    ExampleCreate, ExampleUpdate, ExampleResponse, ExampleListResponse,
)


class ExampleService:
    """示例业务服务"""

    def __init__(self, db_client: DbClient):
        self._db = db_client

    def create(self, data: ExampleCreate) -> dict:
        """创建"""
        model = ExampleModel(
            name=data.name,
            description=data.description,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        created = self._db.create(model)
        logger.info(f"Example created: {created.id}")
        return success_response(
            ExampleResponse.model_validate(created).model_dump()
        )

    def get_list(
        self, current: int = 1, size: int = 20, status: Optional[str] = None
    ) -> dict:
        """分页列表"""
        filters = {}
        if status:
            filters["status"] = status
        skip = (current - 1) * size
        items = self._db.get_all(ExampleModel, skip=skip, limit=size, filters=filters or None)
        total = self._db.count(ExampleModel, filters=filters or None)
        records = [ExampleResponse.model_validate(i).model_dump() for i in items]
        return success_response(
            ExampleListResponse(records=records, total=total, current=current, size=size).model_dump()
        )

    def get(self, item_id: int) -> dict:
        """详情"""
        item = self._db.get(ExampleModel, item_id)
        if item is None:
            raise NotFoundError("Example", item_id)
        return success_response(ExampleResponse.model_validate(item).model_dump())

    def update(self, item_id: int, data: ExampleUpdate, manager=None) -> dict:
        """更新"""
        item = self._db.get(ExampleModel, item_id)
        if item is None:
            raise NotFoundError("Example", item_id)

        update_data = {"updated_at": datetime.now()}
        if data.name is not None:
            update_data["name"] = data.name
        if data.description is not None:
            update_data["description"] = data.description

        updated = self._db.update(ExampleModel, item_id, update_data)
        logger.info(f"Example updated: {item_id}")
        return success_response(ExampleResponse.model_validate(updated).model_dump())

    def delete(self, item_id: int, manager=None) -> dict:
        """删除（可级联清理关联资源）"""
        item = self._db.get(ExampleModel, item_id)
        if item is None:
            raise NotFoundError("Example", item_id)
        self._db.delete(ExampleModel, item_id)
        logger.info(f"Example deleted: {item_id}")
        return success_response(msg="Deleted successfully")
```

---

## 11. 管理器层 (Manager)

### 职责

- 管理**有状态资源**（子进程、线程、连接池）
- 每个实例管理**一类资源**（如 StreamManager 管理所有摄像头的流）
- 提供 `start_xxx()` / `stop_xxx()` / `shutdown()` 接口
- 由 deps.py 以单例形式管理

### 模板代码

```python
# app/managers/example_manager.py
from __future__ import annotations
from typing import Dict, Optional
from loguru import logger

from app.database.db_client import DbClient


class ExampleManager:
    """示例管理器：管理某类资源的生命周期"""

    def __init__(self, db_client: DbClient, infra_service=None):
        self._db = db_client
        self._infra = infra_service
        self._resources: Dict[int, SomeResource] = {}  # camera_id -> resource

    def start(self, item_id: int, **params) -> None:
        """启动资源"""
        if item_id in self._resources:
            logger.warning(f"Resource for {item_id} already running")
            return
        resource = SomeResource(item_id, **params)
        resource.start()
        self._resources[item_id] = resource
        logger.info(f"Resource started for {item_id}")

    def stop(self, item_id: int) -> None:
        """停止单个资源"""
        resource = self._resources.pop(item_id, None)
        if resource:
            resource.stop()
            logger.info(f"Resource stopped for {item_id}")

    def get_status(self, item_id: int) -> dict:
        """查询状态"""
        resource = self._resources.get(item_id)
        if resource is None:
            return {"status": "not_started"}
        return {"status": "running"}

    def shutdown(self) -> None:
        """关闭所有资源（应用关闭时调用）"""
        for item_id in list(self._resources.keys()):
            self.stop(item_id)
        logger.info("ExampleManager shutdown complete")
```

---

## 12. API 路由层

### 模板代码

```python
# app/api/v1/example.py
from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_example_service, get_some_manager
from app.schemas.example import ExampleCreate, ExampleUpdate
from app.services.example_service import ExampleService
from app.managers.example_manager import ExampleManager

router = APIRouter()


@router.post("")
async def create(
    data: ExampleCreate,
    service: ExampleService = Depends(get_example_service),
):
    """创建资源"""
    return service.create(data)


@router.get("")
async def get_list(
    current: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status: Optional[str] = None,
    service: ExampleService = Depends(get_example_service),
):
    """分页列表"""
    return service.get_list(current, size, status)


@router.get("/{item_id}")
async def get(
    item_id: int,
    service: ExampleService = Depends(get_example_service),
):
    """详情"""
    return service.get(item_id)


@router.put("/{item_id}")
async def update(
    item_id: int,
    data: ExampleUpdate,
    service: ExampleService = Depends(get_example_service),
    manager: ExampleManager = Depends(get_some_manager),
):
    """更新"""
    return service.update(item_id, data, manager)


@router.delete("/{item_id}")
async def delete(
    item_id: int,
    service: ExampleService = Depends(get_example_service),
    manager: ExampleManager = Depends(get_some_manager),
):
    """删除"""
    return service.delete(item_id, manager)
```

### 路由注册

```python
# app/api/v1/router.py
from fastapi import APIRouter
from app.api.v1.example import router as example_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(example_router, prefix="/examples", tags=["examples"])
```

### 路由设计约定

| 操作 | HTTP 方法 | 路径 | 说明 |
|------|----------|------|------|
| 创建 | POST | `/` | Body 传入 Schema |
| 列表 | GET | `/` | Query 传分页参数 |
| 详情 | GET | `/{id}` | Path 传 ID |
| 更新 | PUT | `/{id}` | Body 传入 Schema |
| 删除 | DELETE | `/{id}` | Path 传 ID |
| 批量启动 | POST | `/batch-start` | Body 传入 ID 列表 |
| 批量停止 | POST | `/batch-stop` | Body 传入 ID 列表 |
| 操作接口 | POST | `/{id}/action` | 特定操作 |

---

## 13. 多进程基类 (BaseProcess)

### 适用场景

CPU 密集型任务（如图像处理、AI 推理），需要绕过 GIL 在独立进程运行。

### 类图

```
multiprocessing.Process
    └── BaseProcess (抽象基类)
            ├── MotionDetectorProcess
            ├── SubStreamDecoderProcess
            └── VlmAnalyzerProcess
```

### 模板代码

```python
# 继承 BaseProcess 的子进程模板
from app.core.base_process import BaseProcess
import multiprocessing
from typing import Optional


class MyProcess(BaseProcess):
    """自定义处理进程"""

    def __init__(
        self,
        camera_id: int,
        result_queue: Optional[multiprocessing.Queue] = None,
        stop_event: Optional[multiprocessing.Event] = None,
    ):
        super().__init__(
            camera_id=camera_id,
            output_queue=result_queue,
            stop_event=stop_event,
            name=f"MyProcess-camera-{camera_id}",
        )

    def on_start(self) -> None:
        """进程启动时的初始化（在子进程中执行）"""
        # 加载模型、初始化资源
        pass

    def _process(self) -> None:
        """每轮循环执行的处理逻辑（必须实现）"""
        # 1. 获取数据
        # 2. 处理数据
        # 3. 发送结果
        self.send_message({"type": "result", "data": "..."})

    def on_stop(self) -> None:
        """进程停止时的清理"""
        pass
```

### BaseProcess 核心机制

| 方法 | 说明 |
|------|------|
| `_process()` | **抽象方法**，子类必须实现，每轮循环调用一次 |
| `run()` | 进程入口，自动循环调用 `_process()` 直到停止 |
| `stop()` | 设置停止信号，通知进程退出 |
| `send_message(data)` | 通过输出队列向外部发送消息 |
| `receive_message(timeout)` | 从输入队列接收外部消息 |
| `on_start()` / `on_stop()` / `on_error()` | 生命周期钩子，子类可重写 |

---

## 14. 后台工作线程 (BaseWorker)

### 适用场景

I/O 密集型周期性任务（如数据库写入、文件监控、定期清理），在守护线程中运行。

### 模板代码

```python
import threading
from typing import Optional
from loguru import logger


class BaseWorker:
    """后台工作线程基类"""

    def __init__(self, name: str = "Worker", interval: float = 1.0):
        self._name = name
        self._interval = interval
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """启动工作线程"""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name=self._name, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """通知工作线程停止"""
        self._stop_event.set()

    def _run(self) -> None:
        """线程主循环"""
        while not self._stop_event.is_set():
            try:
                self._execute()
            except Exception as e:
                logger.error(f"[{self._name}] Error: {e}")
            self._stop_event.wait(self._interval)

    def _execute(self) -> None:
        """[子类实现] 每轮执行的具体逻辑"""
        raise NotImplementedError
```

---

## 15. 事件总线 (EventBus)

### 适用场景

模块间解耦通信，发布-订阅模式。

### 模板代码

```python
# app/core/event_bus.py
from enum import Enum
from typing import Any, Callable, Dict, List
from loguru import logger


class EventType(str, Enum):
    """事件类型枚举"""
    ITEM_CREATED = "item_created"
    ITEM_UPDATED = "item_updated"
    ITEM_DELETED = "item_deleted"


class EventBus:
    """事件总线（单例模式）"""

    _instance: EventBus | None = None

    def __new__(cls) -> EventBus:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._subscribers: Dict[EventType, List[Callable]] = {}
        return cls._instance

    def subscribe(self, event_type: EventType, callback: Callable) -> None:
        """订阅事件"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    def unsubscribe(self, event_type: EventType, callback: Callable) -> None:
        """取消订阅"""
        if event_type in self._subscribers:
            self._subscribers[event_type] = [
                cb for cb in self._subscribers[event_type] if cb != callback
            ]

    async def publish(self, event_type: EventType, data: Any = None) -> None:
        """异步发布事件"""
        callbacks = self._subscribers.get(event_type, [])
        for callback in callbacks:
            try:
                import asyncio
                if asyncio.iscoroutinefunction(callback):
                    await callback(data)
                else:
                    callback(data)
            except Exception as e:
                logger.error(f"Event callback error: {e}")

    def publish_sync(self, event_type: EventType, data: Any = None) -> None:
        """同步发布事件"""
        callbacks = self._subscribers.get(event_type, [])
        for callback in callbacks:
            try:
                callback(data)
            except Exception as e:
                logger.error(f"Event callback error: {e}")


# 全局单例
event_bus = EventBus()
```

### 使用方式

```python
# 发布事件（在 Manager/Service 中）
await event_bus.publish(EventType.ITEM_CREATED, {"id": 1, "name": "test"})

# 订阅事件（在 Worker 或其他 Manager 中）
event_bus.subscribe(EventType.ITEM_CREATED, self._on_item_created)
```

---

## 16. 定时任务调度 (Scheduler)

### 模板代码

```python
# app/core/scheduler.py
from __future__ import annotations
from apscheduler.schedulers.background import BackgroundScheduler
from loguru import logger
from app.config import settings

_scheduler: BackgroundScheduler | None = None


def _my_scheduled_job() -> None:
    """定时任务逻辑"""
    try:
        from app.api.deps import get_some_manager
        manager = get_some_manager()
        manager.do_periodic_task()
    except Exception as e:
        logger.error(f"[Scheduler] Job failed: {e}")


def start_scheduler() -> None:
    """启动调度器"""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        return
    _scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    _scheduler.add_job(
        func=_my_scheduled_job,
        trigger="interval",
        seconds=3600,      # 间隔秒数
        id="my_job",
        name="定时任务描述",
        max_instances=1,    # 防止重叠执行
    )
    _scheduler.start()
    logger.info("[Scheduler] Started")


def stop_scheduler() -> None:
    """停止调度器"""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=True)
    _scheduler = None
```

---

## 17. 广播队列 (BroadcastQueue)

### 适用场景

多进程间的高性能帧数据共享：一个生产者写入，多个消费者独立读取。

### 核心设计

- **环形缓冲区**：固定大小数组，自动覆盖最旧帧
- **独立游标**：每个消费者维护独立读取位置，互不阻塞
- **写入加锁、读取无锁**：生产者写入加锁，消费者只读无锁
- **慢消费者容灾**：落后超过缓冲区容量时自动跳过旧帧

### 使用流程

```python
# 1. 主进程创建广播队列
bq = BroadcastQueue(frame_height=480, frame_width=640, max_slots=50)

# 2. 将 queue_info 传递给子进程
queue_info = bq.queue_info

# 3. 生产者写入帧（在解码进程中）
bq.put_frame(frame, timestamp)

# 4. 消费者创建读取器（在子进程中）
reader = BroadcastQueueReader.from_queue_info(
    consumer_id=f"motion-{camera_id}",
    queue_info=queue_info,
    start_from_latest=True,
)

# 5. 消费者读取帧
result = reader.get_frame()           # 按序读取下一帧
result = reader.get_latest_frame()    # 跳过中间帧，直接获取最新帧

# 6. 清理
reader.close()
bq.cleanup()
```

---

## 18. 基础设施服务层 (Infra)

### 职责

封装外部服务调用（HTTP API、命令行工具、第三方 SDK），提供干净的 Python 接口。

### 模板代码

```python
# app/infra/example_api_service.py
from __future__ import annotations
from typing import Any, Dict, Optional
import httpx
from loguru import logger
from app.config import settings
from app.core.exceptions import ExternalServiceError


class ExampleApiService:
    """外部 API 服务封装"""

    def __init__(self):
        self._base_url = f"http://{settings.example.host}:{settings.example.port}"
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self._base_url, timeout=10.0)
        return self._client

    async def call_api(self, endpoint: str, params: Dict[str, Any] = None) -> Dict:
        """调用外部 API"""
        client = await self._get_client()
        try:
            response = await client.post(endpoint, json=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"API call failed: {endpoint} - {e}")
            raise ExternalServiceError(f"API call failed: {e}")

    async def close(self) -> None:
        """关闭 HTTP 客户端"""
        if self._client:
            await self._client.aclose()
```

---

## 19. 新增业务模块完整流程

以新增一个 `task`（任务管理）模块为例：

### Step 1: 创建数据模型

```python
# app/database/models/task.py
from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class TaskModel(SQLModel, table=True):
    __tablename__ = "task"
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    status: str = Field(default="pending")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
```

### Step 2: 注册模型导出

```python
# app/database/models/__init__.py — 添加:
from app.database.models.task import TaskModel
__all__ = [..., "TaskModel"]
```

### Step 3: 创建 Schema

```python
# app/schemas/task.py
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class TaskCreate(BaseModel):
    title: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None

class TaskResponse(BaseModel):
    id: int
    title: str
    status: str
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class TaskListResponse(BaseModel):
    records: List[TaskResponse]
    total: int
    current: int
    size: int
```

### Step 4: 创建 Service

```python
# app/services/task_service.py
from datetime import datetime
from typing import Optional
from loguru import logger
from app.core.exceptions import NotFoundError
from app.core.response import success_response
from app.database.db_client import DbClient
from app.database.models.task import TaskModel
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskListResponse


class TaskService:
    def __init__(self, db_client: DbClient):
        self._db = db_client

    def create(self, data: TaskCreate) -> dict:
        model = TaskModel(title=data.title, created_at=datetime.now(), updated_at=datetime.now())
        created = self._db.create(model)
        logger.info(f"Task created: {created.id}")
        return success_response(TaskResponse.model_validate(created).model_dump())

    def get_list(self, current: int = 1, size: int = 20, status: Optional[str] = None) -> dict:
        filters = {"status": status} if status else None
        skip = (current - 1) * size
        items = self._db.get_all(TaskModel, skip=skip, limit=size, filters=filters)
        total = self._db.count(TaskModel, filters=filters)
        records = [TaskResponse.model_validate(i).model_dump() for i in items]
        return success_response(
            TaskListResponse(records=records, total=total, current=current, size=size).model_dump()
        )

    def get(self, task_id: int) -> dict:
        item = self._db.get(TaskModel, task_id)
        if item is None:
            raise NotFoundError("Task", task_id)
        return success_response(TaskResponse.model_validate(item).model_dump())

    def update(self, task_id: int, data: TaskUpdate) -> dict:
        item = self._db.get(TaskModel, task_id)
        if item is None:
            raise NotFoundError("Task", task_id)
        update_data = {"updated_at": datetime.now()}
        if data.title is not None:
            update_data["title"] = data.title
        if data.status is not None:
            update_data["status"] = data.status
        updated = self._db.update(TaskModel, task_id, update_data)
        return success_response(TaskResponse.model_validate(updated).model_dump())

    def delete(self, task_id: int) -> dict:
        item = self._db.get(TaskModel, task_id)
        if item is None:
            raise NotFoundError("Task", task_id)
        self._db.delete(TaskModel, task_id)
        return success_response(msg="Deleted successfully")
```

### Step 5: 注册依赖注入

```python
# app/api/deps.py — 添加:
from app.services.task_service import TaskService

def get_task_service() -> TaskService:
    return TaskService(get_db_client())
```

### Step 6: 创建 API 路由

```python
# app/api/v1/tasks.py
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.api.deps import get_task_service
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.task_service import TaskService

router = APIRouter()


@router.post("")
async def create(data: TaskCreate, service: TaskService = Depends(get_task_service)):
    return service.create(data)

@router.get("")
async def get_list(
    current: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status: Optional[str] = None,
    service: TaskService = Depends(get_task_service),
):
    return service.get_list(current, size, status)

@router.get("/{task_id}")
async def get(task_id: int, service: TaskService = Depends(get_task_service)):
    return service.get(task_id)

@router.put("/{task_id}")
async def update(task_id: int, data: TaskUpdate, service: TaskService = Depends(get_task_service)):
    return service.update(task_id, data)

@router.delete("/{task_id}")
async def delete(task_id: int, service: TaskService = Depends(get_task_service)):
    return service.delete(task_id)
```

### Step 7: 注册路由

```python
# app/api/v1/router.py — 添加:
from app.api.v1.tasks import router as tasks_router
api_router.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
```

### Step 8: (可选) 添加异常类

```python
# app/core/exceptions.py — 添加:
class TaskNotFoundError(AppException):
    def __init__(self, task_id: int | None = None):
        msg = f"Task not found: {task_id}" if task_id else "Task not found"
        super().__init__(code=404, msg=msg)
```

### Step 9: (可选) 添加定时任务

```python
# app/core/scheduler.py — 在 start_scheduler() 中添加:
_scheduler.add_job(
    func=_task_cleanup_job,
    trigger="interval",
    seconds=86400,
    id="task_cleanup",
    name="过期任务清理",
    max_instances=1,
)
```

---

## 20. 技术栈清单

| 分类 | 技术 | 版本 | 用途 |
|------|------|------|------|
| Web 框架 | FastAPI | >=0.115.0 | 异步 HTTP 框架 |
| ASGI 服务器 | Uvicorn | >=0.32.0 | 生产级 ASGI 服务器 |
| ORM | SQLModel | >=0.0.22 | 数据库模型 (Pydantic + SQLAlchemy) |
| 数据库驱动 | aiosqlite / aiomysql | >=0.20.0 / >=0.2.0 | SQLite / MySQL 异步驱动 |
| 配置管理 | pydantic-settings + PyYAML | >=2.0.0 / >=6.0.0 | 三级配置优先级 |
| HTTP 客户端 | httpx | >=0.28.0 | 异步 HTTP 调用 |
| 日志 | Loguru | >=0.7.0 | 结构化日志 |
| 定时任务 | APScheduler | >=3.11.0 | 后台定时任务调度 |
| 系统监控 | psutil | >=6.0.0 | 进程/系统资源监控 |
| 异步文件 | aiofiles | >=24.1.0 | 异步文件读写 |
| 视频处理 | OpenCV + PyAV | >=4.10.0 / >=13.0.0 | 视频解码/处理 |
| 数值计算 | NumPy | >=1.26.0 | 帧数据处理 |
| PDF 生成 | ReportLab | >=4.0.0 | PDF 文档生成 |

---

## 附录: 开发规范速查

### 命名规范

| 层次 | 文件名 | 类名 | 实例名 |
|------|-------|------|-------|
| Model | `camera.py` | `CameraModel` | `camera` |
| Schema | `camera.py` | `CameraCreate` / `CameraResponse` | `camera_data` / `records` |
| Service | `camera_service.py` | `CameraService` | `service` |
| Manager | `stream_manager.py` | `StreamManager` | `stream_manager` |
| Process | `motion_detector.py` | `MotionDetectorProcess` | `detector` |
| API | `cameras.py` | `router` | — |

### 方法命名约定

| 操作 | Service 方法 | Manager 方法 | API 路由 |
|------|-------------|-------------|---------|
| 创建 | `create_xxx()` | — | `POST /` |
| 列表 | `get_xxx_list()` | — | `GET /` |
| 详情 | `get_xxx()` | `get_xxx_status()` | `GET /{id}` |
| 更新 | `update_xxx()` | — | `PUT /{id}` |
| 删除 | `delete_xxx()` | — | `DELETE /{id}` |
| 启动 | — | `start_xxx()` | `POST /start/{id}` |
| 停止 | — | `stop_xxx()` | `POST /stop/{id}` |
| 批量启动 | `batch_start_xxx()` | `batch_start_xxx()` | `POST /batch-start` |
| 关闭全部 | — | `shutdown()` | — |

### 依赖方向（单向，禁止反向依赖）

```
API → Service → Manager → Process/Worker
                 ↓              ↓
              DbClient      EventBus
                 ↓              ↓
              SQLModel    BroadcastQueue
```
