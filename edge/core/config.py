import os
from pathlib import Path
from typing import Optional
import yaml
from pydantic import BaseModel


class SdkConfig(BaseModel):
    """Astrall SDK 配置"""
    config_path: str = "astrall_core/configs/robot.yaml"  # SDK 配置文件路径


class CameraConfig(BaseModel):
    """摄像头采集配置"""
    fps: int = 15              # 采集帧率
    quality: int = 80          # JPEG 编码质量 (0~100)
    target_width: int = 640    # 目标图像宽度
    target_height: int = 480   # 目标图像高度
    upload_every: int = 1      # 每隔 N 帧上传一次（1 表示每帧都上传）


class HeartbeatConfig(BaseModel):
    """心跳上报配置"""
    interval: int = 5  # 心跳间隔（秒）


class CommandPollConfig(BaseModel):
    """指令轮询配置"""
    interval: int = 1  # 轮询间隔（秒）


class EdgeConfig(BaseModel):
    """边缘端总配置，聚合所有子配置"""
    device_id: str = "titan-001"                      # 设备唯一标识
    cloud_url: str = "http://localhost:8000"           # 云端服务地址
    sdk: SdkConfig = SdkConfig()                       # SDK 配置
    camera: CameraConfig = CameraConfig()               # 摄像头配置
    heartbeat: HeartbeatConfig = HeartbeatConfig()       # 心跳配置
    command_poll: CommandPollConfig = CommandPollConfig() # 指令轮询配置


def load_config(config_path: Optional[str] = None) -> EdgeConfig:
    """从 YAML 文件加载配置，文件不存在时使用默认值"""
    if config_path is None:
        config_path = "config.yaml"

    path = Path(config_path)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            yaml_config = yaml.safe_load(f) or {}
        return EdgeConfig(**yaml_config)

    return EdgeConfig()
