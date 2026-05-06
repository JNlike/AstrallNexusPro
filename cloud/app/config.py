import os
from pathlib import Path
import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录（cloud/app 的上级目录）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_yaml_config() -> dict:
    """从 YAML 配置文件加载配置，支持通过环境变量 CONFIG_FILE 指定路径"""
    config_file = os.environ.get("CONFIG_FILE", str(_PROJECT_ROOT / "config.yaml"))
    config_path = Path(config_file)
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


_yaml_config = _load_yaml_config()


class ServerSettings(BaseSettings):
    """服务器配置（主机、端口）"""
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    model_config = SettingsConfigDict(env_prefix="SERVER_")

    def __init__(self, **kwargs):
        cfg = _yaml_config.get("server", {})
        for key, val in cfg.items():
            kwargs.setdefault(key, val)
        super().__init__(**kwargs)


class DatabaseSettings(BaseSettings):
    """数据库配置（类型、路径）"""
    db_type: str = Field(default="sqlite")
    db_path: str = Field(default="./data/app.db")

    model_config = SettingsConfigDict(env_prefix="DB_")

    def __init__(self, **kwargs):
        cfg = _yaml_config.get("database", {})
        for key, val in cfg.items():
            kwargs.setdefault(key, val)
        super().__init__(**kwargs)
        # 将相对路径转换为绝对路径
        p = Path(self.db_path)
        self.db_path = str(p if p.is_absolute() else _PROJECT_ROOT / p)


class YoloSettings(BaseSettings):
    """YOLO 模型配置（模型路径、推理设备）"""
    model_path: str = Field(default="./models/yolov8n.pt")
    device: str = Field(default="cpu")

    model_config = SettingsConfigDict(env_prefix="YOLO_", protected_namespaces=())

    def __init__(self, **kwargs):
        cfg = _yaml_config.get("yolo", {})
        for key, val in cfg.items():
            kwargs.setdefault(key, val)
        super().__init__(**kwargs)
        p = Path(self.model_path)
        self.model_path = str(p if p.is_absolute() else _PROJECT_ROOT / p)


class ZlmSettings(BaseSettings):
    """ZLMediaKit 流媒体服务器配置"""
    url: str = Field(default="http://localhost")                                # ZLM API 地址
    secret: str = Field(default="xHONN0SN8oM8TXSzmLjvfGtiBKtIwquh")            # API 密钥
    rtmp_push_url: str = Field(default="rtmp://localhost:1935/live/{device_id}") # RTMP 推流地址模板

    model_config = SettingsConfigDict(env_prefix="ZLM_")

    def __init__(self, **kwargs):
        cfg = _yaml_config.get("zlmediakit", {})
        for key, val in cfg.items():
            kwargs.setdefault(key, val)
        super().__init__(**kwargs)


class LoggingSettings(BaseSettings):
    """日志配置"""
    level: str = Field(default="DEBUG")  # 日志级别
    path: str = Field(default="./logs")   # 日志文件目录

    model_config = SettingsConfigDict(env_prefix="LOG_")

    def __init__(self, **kwargs):
        cfg = _yaml_config.get("logging", {})
        for key, val in cfg.items():
            kwargs.setdefault(key, val)
        super().__init__(**kwargs)
        p = Path(self.path)
        self.path = str(p if p.is_absolute() else _PROJECT_ROOT / p)


class Settings(BaseSettings):
    """全局配置聚合类"""
    server: ServerSettings = Field(default_factory=ServerSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    yolo: YoloSettings = Field(default_factory=YoloSettings)
    zlm: ZlmSettings = Field(default_factory=ZlmSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)


# 全局配置单例
settings = Settings()
