# AstrallNexus 项目规划文档

> 版本：v2.0 | 日期：2026-05-05

---

## 1. 项目概述

**AstrallNexus** 是基于吠云·泰坦四足机器狗的分布式管控平台，整合边缘计算、云端AI与Web可视化，实现对机器狗设备的远程监控、智能识别与指挥控制。

### 1.1 核心目标

- **视频流传输**：机器狗摄像头画面实时传输至云端，经 YOLO 目标识别后通过流媒体服务器分发至浏览器
- **设备监控**：实时展示设备在线状态、位姿、IMU数据、电池电量等信息
- **远程控制**：支持速度指令下发、运动模式切换等控制功能
- **低耦合设计**：各模块职责清晰，便于独立开发、测试与扩展

### 1.2 系统架构总览

```
┌─────────────────┐    UDP H.264    ┌─────────────────┐     HTTP POST     ┌─────────────────┐
│   机器狗设备     │ ───────────────► │   Edge 边缘端    │ ────────────────► │   Cloud 云端     │
│  (AstrallDog)   │                  │   (SDK集成)      │                  │  (FASTAPI)      │
│  摄像头采集      │                  │  JPEG压缩上传    │                  │   YOLO检测      │
└─────────────────┘                  └────────┬────────┘                  └────────┬────────┘
                                              │                                   │
                                              │ HTTP GET 命令                      │ RTMP
                                              │                                   ▼
                                              │                         ┌─────────────────┐
                                              │                         │  ZLMediaKit     │
                                              │                         │ 流媒体服务器    │
                                              │                         └────────┬────────┘
                                              │                                  │
                                              │                                  │ HTTP-FLV/WebRTC
                                              ▼                                  ▼
                                    ┌─────────────────┐                 ┌─────────────────┐
                                    │    数据库        │                 │   Web 浏览器    │
                                    │  (状态/检测记录) │                 │ 视频播放+状态   │
                                    └─────────────────┘                 └─────────────────┘
```

### 1.3 技术栈

| 层级 | 组件 | 技术选型 | 说明 |
|------|------|---------|------|
| **机器狗** | SDK | libAstrallRobot | 官方 Python API，提供摄像头、IMU、控制接口 |
| **Edge 端** | 框架 | Python asyncio | 异步数据采集与上报 |
| **Edge 端** | 编解码 | FFmpeg (SDK内置) | H.264 解码为 RGB 帧 |
| **Cloud 端** | 框架 | FastAPI + Uvicorn | REST API、WebSocket、高性能异步服务 |
| **Cloud 端** | 目标识别 | YOLO (ultralytics) | 独立进程运行，避免 GIL 阻塞 |
| **流媒体** | 服务器 | ZLMediaKit | RTMP推流、HTTP-FLV/WebRTC分发 |
| **数据库** | 存储 | SQLModel + SQLite | 设备状态、检测记录存储 |
| **前端** | 技术 | 原生 HTML/CSS/JS | Demo 阶段快速验证 |
| **容器化** | 编排 | Docker + Docker Compose | Cloud + ZLMediaKit 一键部署 |

---

## 2. 项目目录结构

```
AstrallNexus/
├── edge/                              # 边缘端 — AI 算力盒子
│   ├── core/                          # 核心功能层
│   │   ├── __init__.py
│   │   ├── config.py                  # 配置管理（读取 config.yaml）
│   │   ├── robot_controller.py        # 机器狗控制（封装 libAstrallRobot）
│   │   ├── camera_manager.py          # 摄像头帧采集与压缩
│   │   └── sensor_manager.py          # IMU/状态订阅与上报
│   ├── comm/                          # 通信层（HTTP）
│   │   ├── __init__.py
│   │   └── http_client.py             # HTTP 客户端（数据上报、命令拉取）
│   ├── config.yaml                    # 静态配置文件
│   ├── main.py                        # 边缘端入口
│   └── requirements.txt               # 依赖声明
│
├── cloud/                             # 云服务器 — FastAPI 应用
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI 应用入口
│   │   ├── config.py                  # 配置管理（pydantic-settings）
│   │   │
│   │   ├── api/                       # API 路由层
│   │   │   ├── __init__.py
│   │   │   ├── deps.py                # 依赖注入提供者
│   │   │   ├── hook_router.py         # ZLMediaKit Webhook 回调
│   │   │   └── v1/                    # v1 版本 API
│   │   │       ├── __init__.py
│   │   │       ├── router.py          # 总路由聚合
│   │   │       ├── devices.py         # 设备管理 REST API
│   │   │       ├── commands.py        # 命令下发 REST API
│   │   │       ├── telemetry.py       # 遥测数据查询 REST API
│   │   │       └── streams.py         # 流管理 REST API
│   │   │
│   │   ├── schemas/                   # Schema 层 — 请求/响应校验
│   │   │   ├── __init__.py
│   │   │   ├── device.py              # 设备相关模型
│   │   │   ├── command.py             # 命令相关模型
│   │   │   ├── telemetry.py           # 遥测数据模型
│   │   │   └── detection.py           # 检测结果模型
│   │   │
│   │   ├── services/                  # Service 层 — 业务逻辑协调
│   │   │   ├── __init__.py
│   │   │   ├── device_service.py      # 设备管理服务
│   │   │   ├── command_service.py     # 命令下发服务
│   │   │   ├── telemetry_service.py   # 遥测数据服务
│   │   │   └── stream_service.py      # 流管理服务
│   │   │
│   │   ├── managers/                  # Manager 层 — 资源/进程生命周期管理
│   │   │   ├── __init__.py
│   │   │   ├── device_manager.py      # 设备状态管理
│   │   │   └── stream_pusher_manager.py # RTMP推流管理
│   │   │
│   │   ├── processes/                 # Process 层 — CPU 密集型独立进程
│   │   │   ├── __init__.py
│   │   │   └── yolo_detector.py       # YOLO 目标识别进程
│   │   │
│   │   ├── infra/                     # 基础设施层 — 外部服务封装
│   │   │   ├── __init__.py
│   │   │   ├── zlm_api_client.py      # ZLMediaKit REST API 封装
│   │   │   └── ffmpeg_service.py      # FFmpeg 视频处理服务
│   │   │
│   │   ├── database/                   # 数据库层
│   │   │   ├── __init__.py
│   │   │   ├── db_client.py           # 通用 CRUD 客户端
│   │   │   ├── session.py             # 数据库引擎与会话管理
│   │   │   └── models/                # SQLModel 数据模型
│   │   │       ├── __init__.py
│   │   │       ├── device.py
│   │   │       ├── telemetry.py
│   │   │       └── detection.py
│   │   │
│   │   └── core/                      # 核心组件
│   │       ├── __init__.py
│   │       ├── response.py            # 统一响应格式
│   │       ├── exceptions.py          # 自定义异常体系
│   │       ├── event_bus.py           # 事件总线
│   │       └── logger.py              # Loguru 日志配置
│   ├── config.yaml                    # 静态配置文件
│   ├── data/                          # 数据库文件目录
│   ├── logs/                          # 日志目录
│   ├── Dockerfile
│   └── requirements.txt
│
├── web/                               # 浏览器前端
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css              # 全局样式
│   │   └── js/
│   │       ├── api.js                 # 后端接口调用
│   │       ├── stream_player.js       # 视频流播放器
│   │       └── status_panel.js        # 状态面板渲染
│   ├── index.html                     # 主页面（设备列表）
│   └── device.html                    # 设备详情页（视频+控制）
│
├── shared/                            # 边缘端与云端共享定义
│   ├── __init__.py
│   ├── schemas.py                     # 共享消息体结构 (Pydantic)
│   └── enums.py                       # 命令类型、设备状态等枚举
│
├── deploy/                            # 部署配置
│   ├── docker-compose.yml             # 全栈编排（Cloud + ZLMediaKit）
│   └── nginx.conf                     # 反向代理配置
│
├── guid/                              # 项目文档
│   └── AstrallNexusPro_Planning.md    # 本文档
│
├── .gitignore
└── README.md
```

### 2.1 目录职责说明

| 目录 | 职责 | 状态 |
|------|------|------|
| `edge/core/` | SDK 集成、摄像头采集、传感器数据管理 | 业务核心 |
| `edge/comm/` | HTTP 通信实现（数据上报、命令拉取） | 基础设施 |
| `cloud/app/api/` | REST API 路由定义、参数校验 | 对外接口 |
| `cloud/app/services/` | 业务逻辑协调、数据校验 | 业务核心 |
| `cloud/app/managers/` | 设备状态、推流任务的生命周期管理 | 资源管理 |
| `cloud/app/processes/` | CPU 密集任务（YOLO）的独立进程封装 | 计算密集 |
| `cloud/app/infra/` | ZLMediaKit、FFmpeg 等外部服务封装 | 基础设施 |
| `cloud/app/database/` | SQLModel 数据模型与数据库操作 | 数据持久化 |
| `shared/` | 跨模块共享的数据结构与枚举定义 | 共享契约 |

---

## 3. 数据流设计

### 3.1 视频流链路

```
机器狗端：
  摄像头采集 → H.264 编码 → UDP 推送到 Edge 6000 端口

Edge 端：
  UDP 接收 → FFmpeg 解码 → RGB 帧 → JPEG 压缩 → HTTP POST 到 Cloud

Cloud 端：
  HTTP 接收 JPEG → numpy 解码 → YOLO 检测 → 绘制检测框 → FFmpeg 编码 → RTMP 推流到 ZLMediaKit

ZLMediaKit：
  RTMP 接收 → 转封装 → HTTP-FLV / WebRTC 输出

浏览器：
  HTTP-FLV/WebRTC 拉流 → 播放
```

### 3.2 控制流链路

```
浏览器 → REST API (/api/v1/devices/{id}/command) → command_service → 命令队列 → HTTP 轮询（Edge 定期拉取）
                                                                                    ↓
                                                                         Edge → robot_controller → libAstrallRobot
```

### 3.3 状态流链路

```
libAstrallRobot → sensor_manager (Edge) → HTTP POST → Cloud telemetry_service → 数据库存储
                                                                              ↓
                                                                       WebSocket / REST 查询 → 浏览器状态面板
```

### 3.4 关键数据流延时分析

| 环节 | 延时预估 | 优化策略 |
|------|---------|---------|
| 机器狗编码 → Edge | < 50ms | 硬件编码加速 |
| Edge 解码 → 压缩 → 上传 | 50-100ms | 仅保留最新帧，丢弃老旧帧 |
| Cloud YOLO 推理 | 30-50ms (GPU) | 独立进程隔离 |
| Cloud → ZLMediaKit | < 20ms | 本地网络 |
| ZLMediaKit → 浏览器 | 100-200ms | HTTP-FLV 低延迟模式 |
| **端到端总延时** | **300-500ms** | - |

---

## 4. HTTP API 接口定义

### 4.1 Edge → Cloud 数据上报接口

| API 路径 | HTTP 方法 | 功能描述 |
|----------|----------|----------|
| `/api/v1/ingest/{device_id}/frame` | POST | 上报摄像头帧（JPEG 二进制） |
| `/api/v1/ingest/{device_id}/imu` | POST | 上报 IMU 数据 |
| `/api/v1/ingest/{device_id}/status` | POST | 上报设备状态 |
| `/api/v1/ingest/{device_id}/heartbeat` | POST | 心跳上报 |
| `/api/v1/ingest/{device_id}/commands` | GET | 拉取待执行命令（轮询） |

### 4.2 浏览器 → Cloud 控制接口

| API 路径 | HTTP 方法 | 功能描述 |
|----------|----------|----------|
| `/api/v1/devices` | GET | 获取设备列表 |
| `/api/v1/devices/{id}` | GET | 获取设备详情 |
| `/api/v1/devices/{id}/status` | GET | 获取设备实时状态 |
| `/api/v1/devices/{id}/command` | POST | 下发控制命令 |
| `/api/v1/devices/{id}/stop` | POST | 紧急停止 |
| `/api/v1/devices/{id}/telemetry` | GET | 查询历史遥测数据 |

### 4.3 Cloud → ZLMediaKit 接口（通过 infra/zlm_api_client 调用）

| API 路径 | HTTP 方法 | 功能描述 |
|----------|----------|----------|
| `/index/api/addStreamProxy` | POST | 添加拉流代理 |
| `/index/api/close_streams` | POST | 关闭流 |
| `/index/api/getMediaList` | GET | 获取流列表 |
| `/index/api/isMediaOnline` | GET | 检查流是否在线 |
| `/index/api/startRecord` | POST | 开始录制 |

### 4.4 ZLMediaKit → Cloud Webhook

| Webhook 路径 | 触发事件 | 功能描述 |
|--------------|----------|----------|
| `/api/v1/hook/on_publish` | 推流开始 | 鉴权与流创建通知 |
| `/api/v1/hook/on_play` | 播放开始 | 播放鉴权 |
| `/api/v1/hook/on_stream_not_found` | 流不存在 | 流缺失告警 |
| `/api/v1/hook/on_stream_none_reader` | 无人观看 | 可选择关闭流 |

---

## 5. 数据模型定义

### 5.1 共享数据结构

```python
# shared/schemas.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class IMUData(BaseModel):
    accel_x: float
    accel_y: float
    accel_z: float
    gyro_x: float
    gyro_y: float
    gyro_z: float
    roll: float
    pitch: float
    yaw: float

class RobotStatus(BaseModel):
    device_id: str
    timestamp: float
    mode: str
    battery: float
    velocity_vx: float
    velocity_vy: float
    velocity_w: float
    pose_x: float
    pose_y: float
    pose_theta: float
    imu: IMUData

class VelocityCommand(BaseModel):
    vx: float
    vy: float
    w: float

class ModeCommand(BaseModel):
    mode: str
```

### 5.2 数据库模型

| 表名 | 字段 | 类型 | 说明 |
|------|------|------|------|
| `devices` | id | VARCHAR | 设备唯一标识 |
| | name | VARCHAR | 设备名称 |
| | status | VARCHAR | 在线状态 |
| | battery | FLOAT | 当前电量 |
| | created_at | DATETIME | 创建时间 |
| | updated_at | DATETIME | 更新时间 |
| `telemetry` | id | INT | 自增主键 |
| | device_id | VARCHAR | 关联设备 |
| | timestamp | DATETIME | 采集时间 |
| | imu_accel_x | FLOAT | IMU 加速度 X |
| | imu_accel_y | FLOAT | IMU 加速度 Y |
| | imu_accel_z | FLOAT | IMU 加速度 Z |
| | imu_gyro_x | FLOAT | IMU 角速度 X |
| | imu_gyro_y | FLOAT | IMU 角速度 Y |
| | imu_gyro_z | FLOAT | IMU 角速度 Z |
| | roll | FLOAT | 滚转角 |
| | pitch | FLOAT | 俯仰角 |
| | yaw | FLOAT | 航向角 |
| `detections` | id | INT | 自增主键 |
| | device_id | VARCHAR | 关联设备 |
| | timestamp | DATETIME | 检测时间 |
| | class_name | VARCHAR | 目标类别 |
| | confidence | FLOAT | 置信度 |
| | bbox_x | FLOAT | 检测框 X |
| | bbox_y | FLOAT | 检测框 Y |
| | bbox_w | FLOAT | 检测框宽度 |
| | bbox_h | FLOAT | 检测框高度 |

---

## 6. Edge 边缘端详细设计

### 6.1 模块职责

| 模块 | 文件 | 职责 |
|------|------|------|
| 配置管理 | `core/config.py` | 读取 config.yaml，提供配置对象 |
| 机器人控制 | `core/robot_controller.py` | 封装 libAstrallRobot SDK |
| 摄像头管理 | `core/camera_manager.py` | 帧采集、JPEG 压缩 |
| 传感器管理 | `core/sensor_manager.py` | IMU/状态订阅与定时上报 |
| HTTP 通信 | `comm/http_client.py` | 数据上报、命令拉取 |

### 6.2 核心类设计

#### RobotController

```python
# edge/core/robot_controller.py
class RobotController:
    def __init__(self, config_path: str)
    def connect(self) -> None                    # 初始化 SDK 连接
    def disconnect(self) -> None                 # 断开连接
    def send_velocity(self, vx, vy, w) -> None   # 速度控制
    def set_mode(self, mode: str) -> None        # 切换运动模式
    def stop(self) -> None                       # 急停
    def get_imu(self) -> IMUData                 # 获取 IMU 数据
    def get_status(self) -> RobotStatus          # 获取设备状态
```

#### CameraManager

```python
# edge/core/camera_manager.py
class CameraManager:
    def __init__(self, transport, device_id: str, fps=15):
        ...
    async def start(self) -> None                # 开始采集循环
    async def stop(self) -> None                 # 停止采集
    def get_latest_frame(self) -> bytes          # 获取最新 JPEG 帧
```

#### HttpClient

```python
# edge/comm/http_client.py
class HttpClient:
    def __init__(self, cloud_url: str, device_id: str):
        ...
    async def connect(self) -> None              # 注册设备
    async def upload_frame(self, frame_bytes: bytes) -> None  # 上传帧
    async def upload_imu(self, imu_data: IMUData) -> None     # 上传 IMU
    async def upload_status(self, status: RobotStatus) -> None # 上传状态
    async def send_heartbeat(self) -> None       # 发送心跳
    async def fetch_commands(self) -> list       # 拉取待执行命令
```

### 6.3 入口流程

```python
# edge/main.py
async def main():
    # 1. 加载配置
    config = load_config("config.yaml")
    
    # 2. 初始化机器人连接
    robot = RobotController(config.sdk_config)
    robot.connect()
    
    # 3. 初始化 HTTP 客户端
    http_client = HttpClient(config.cloud_url, config.device_id)
    await http_client.connect()
    
    # 4. 启动数据采集任务
    tasks = [
        CameraManager(http_client, config.device_id).start(),
        SensorManager(robot, http_client).start(),
        HeartbeatWorker(http_client).start(),
        CommandFetcher(http_client, robot).start(),
    ]
    await asyncio.gather(*tasks)
```

---

## 7. Cloud 云端详细设计

### 7.1 分层架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        HTTP Client / Frontend                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP Request
┌──────────────────────────▼──────────────────────────────────────┐
│  API 层 (app/api/v1/)                                           │
│  路由定义、参数校验、依赖注入                                      │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│  Service 层 (app/services/)                                     │
│  业务逻辑协调、数据校验、数据库操作                                │
└──────────────────────────┬──────────────────────────────────────┘
                           │
           ┌───────────────┼───────────────┐
           │               │               │
┌──────────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
│  Manager 层     │ │  Infra 层   │ │  Database   │
│ (app/managers/) │ │(app/infra/) │ │  (DbClient) │
│ 设备/推流管理   │ │ ZLM/FFmpeg  │ │  CRUD 操作   │
└──────────┬──────┘ └─────────────┘ └─────────────┘
           │
   ┌───────┼───────┐
   │       │       │
┌──▼──┐ ┌─▼───┐ ┌▼──────┐
│Proc │ │Worker│ │EventBus│
│YOLO  │ │线程  │ │事件总线 │
└─────┘ └─────┘ └───────┘
```

### 7.2 API 层关键路由

#### devices.py

```python
# cloud/app/api/v1/devices.py
@router.get("/")
async def list_devices(service: DeviceService = Depends(get_device_service)):
    return service.get_all_devices()

@router.get("/{device_id}")
async def get_device(device_id: str, service: DeviceService = Depends(get_device_service)):
    return service.get_device(device_id)
```

#### commands.py

```python
# cloud/app/api/v1/commands.py
@router.post("/")
async def send_command(
    device_id: str,
    command: CommandSchema,
    service: CommandService = Depends(get_command_service)
):
    return service.send_command(device_id, command)
```

#### ingest.py（Edge 数据上报）

```python
# cloud/app/api/v1/ingest.py
@router.post("/{device_id}/frame")
async def ingest_frame(
    device_id: str,
    frame: bytes = File(...),
    service: StreamService = Depends(get_stream_service)
):
    await service.process_frame(device_id, frame)
    return success_response()
```

### 7.3 Service 层设计

#### DeviceService

```python
# cloud/app/services/device_service.py
class DeviceService:
    def __init__(self, db_client: DbClient, device_manager: DeviceManager):
        ...
    def get_all_devices(self) -> list:
        ...
    def get_device(self, device_id: str) -> dict:
        ...
    def update_device_status(self, device_id: str, status: dict) -> None:
        ...
```

#### StreamService

```python
# cloud/app/services/stream_service.py
class StreamService:
    def __init__(
        self, 
        yolo_process: YoloDetectorProcess, 
        stream_pusher_manager: StreamPusherManager
    ):
        ...
    async def process_frame(self, device_id: str, frame_bytes: bytes) -> None:
        # 1. 发送到 YOLO 进程检测
        detections = await self.yolo_process.detect(frame_bytes)
        # 2. 绘制检测框
        frame_with_boxes = self.draw_detections(frame_bytes, detections)
        # 3. 发送到推流管理器
        await self.stream_pusher_manager.push_frame(device_id, frame_with_boxes)
        # 4. 保存检测记录到数据库
        await self.save_detections(device_id, detections)
```

### 7.4 Manager 层设计

#### DeviceManager

```python
# cloud/app/managers/device_manager.py
class DeviceManager:
    def __init__(self):
        self.devices: dict[str, DeviceState] = {}
    
    def update_heartbeat(self, device_id: str) -> None:
        ...
    def get_device_status(self, device_id: str) -> DeviceState:
        ...
    def is_online(self, device_id: str) -> bool:
        ...
```

#### StreamPusherManager

```python
# cloud/app/managers/stream_pusher_manager.py
class StreamPusherManager:
    def __init__(self, ffmpeg_service: FFmpegService):
        ...
    async def create_pusher(self, device_id: str) -> None:
        # 创建 RTMP 推流进程
        ...
    async def push_frame(self, device_id: str, frame_bytes: bytes) -> None:
        # 推送帧到 FFmpeg 编码器
        ...
    async def stop_pusher(self, device_id: str) -> None:
        ...
```

### 7.5 Process 层设计

#### YoloDetectorProcess

```python
# cloud/app/processes/yolo_detector.py
class YoloDetectorProcess(BaseProcess):
    def __init__(self, model_path: str, device: str = "cuda"):
        ...
    async def detect(self, frame_bytes: bytes) -> list[Detection]:
        # 通过进程间通信调用 YOLO
        ...
```

### 7.6 Infra 层设计

#### ZlmApiClient

```python
# cloud/app/infra/zlm_api_client.py
class ZlmApiClient:
    def __init__(self, zlm_url: str, secret: str):
        ...
    async def get_media_list(self) -> dict:
        ...
    async def is_media_online(self, stream_id: str) -> bool:
        ...
    async def close_stream(self, stream_id: str) -> None:
        ...
```

#### FFmpegService

```python
# cloud/app/infra/ffmpeg_service.py
class FFmpegService:
    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        ...
    async def start_rtmp_pusher(self, input_path: str, rtmp_url: str) -> subprocess.Popen:
        ...
    async def encode_frame(self, frame_bytes: bytes) -> bytes:
        ...
```

---

## 8. Web 前端设计

### 8.1 页面结构

| 页面 | 文件 | 功能 |
|------|------|------|
| 设备列表页 | `index.html` | 展示所有设备状态概览 |
| 设备详情页 | `device.html` | 视频播放 + 状态面板 + 控制按钮 |

### 8.2 设备列表页组件

```
┌─────────────────────────────────────────────────────────────┐
│                    设备总览 Dashboard                        │
├──────────────┬──────────────┬──────────────┬───────────────┤
│  设备卡片 1  │  设备卡片 2  │  设备卡片 3  │    ...        │
│  ● 在线      │  ○ 离线      │  ● 在线      │               │
│  电量: 85%   │  电量: --    │  电量: 62%   │               │
│  位置: (x,y) │              │  位置: (x,y) │               │
│  [查看详情]  │  [查看详情]  │  [查看详情]  │               │
└──────────────┴──────────────┴──────────────┴───────────────┘
```

### 8.3 设备详情页组件

```
┌─────────────────────────────────────────────────────────────┐
│                    设备详情 - Device ID                     │
├─────────────────────────┬───────────────────────────────────┤
│                         │                                   │
│     视频播放器区域       │          状态面板                  │
│   (HTTP-FLV/WebRTC)     │  ┌─────────────────────────┐      │
│                         │  │ 状态: ● 在线            │      │
│                         │  │ 电量: 85%               │      │
│                         │  │ 模式: 自主导航          │      │
│                         │  ├─────────────────────────┤      │
│                         │  │ 位姿信息                │      │
│                         │  │ X: 1.23 m              │      │
│                         │  │ Y: 4.56 m              │      │
│                         │  │ θ: 1.57 rad            │      │
│                         │  ├─────────────────────────┤      │
│                         │  │ IMU 数据                │      │
│                         │  │ Accel: (0.1, 0.2, 9.8)  │      │
│                         │  │ Gyro: (0.0, 0.0, 0.1)   │      │
│                         │  └─────────────────────────┘      │
│                         │                                   │
│                         │          控制面板                  │
│                         │  ┌─────────────────────────┐      │
│                         │  │ [速度控制] [模式切换]     │      │
│                         │  │ [紧急停止]               │      │
│                         │  └─────────────────────────┘      │
└─────────────────────────┴───────────────────────────────────┘
```

### 8.4 前端核心 JS 模块

#### api.js

```javascript
// web/static/js/api.js
class ApiClient {
    constructor(baseUrl) {
        this.baseUrl = baseUrl;
    }
    
    async getDevices() {
        const res = await fetch(`${this.baseUrl}/api/v1/devices`);
        return await res.json();
    }
    
    async getDevice(deviceId) {
        const res = await fetch(`${this.baseUrl}/api/v1/devices/${deviceId}`);
        return await res.json();
    }
    
    async sendCommand(deviceId, command) {
        const res = await fetch(`${this.baseUrl}/api/v1/devices/${deviceId}/command`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(command)
        });
        return await res.json();
    }
}
```

#### stream_player.js

```javascript
// web/static/js/stream_player.js
class StreamPlayer {
    constructor(videoElement, streamUrl) {
        this.videoElement = videoElement;
        this.streamUrl = streamUrl;
    }
    
    async start() {
        // 使用 flv.js 或 hls.js 播放 HTTP-FLV
        // 或使用 WebRTC 连接
    }
    
    stop() {
        // 停止播放
    }
}
```

---

## 9. 部署方案

### 9.1 Docker Compose 配置

```yaml
# deploy/docker-compose.yml
version: '3.8'

services:
  cloud:
    build: ../cloud
    ports:
      - "8000:8000"
    environment:
      - CONFIG_FILE=/app/config.yaml
      - ZLM_URL=http://zlmediakit:80
    volumes:
      - ../cloud/config.yaml:/app/config.yaml
      - ../cloud/data:/app/data
      - ../cloud/logs:/app/logs
    depends_on:
      - zlmediakit

  zlmediakit:
    image: zlmediakit/zlmediakit:latest
    ports:
      - "80:80"
      - "1935:1935"
      - "554:554"
      - "8080:8080"
    volumes:
      - ./zlm/config.ini:/usr/local/etc/zlmediakit/config.ini
      - ./zlm/logs:/usr/local/zlmediakit/logs
      - ./zlm/httpRoot:/usr/local/zlmediakit/httpRoot
```

### 9.2 网络规划

| 网络段 | 用途 | 说明 |
|--------|------|------|
| 10.18.0.0/24 | 机器狗 ↔ Edge | 局域网直连 |
| 10.18.1.0/24 | Edge ↔ Cloud | 内网通信 |
| 外网 | Cloud ↔ 浏览器 | 公网访问 |

### 9.3 端口规划

| 端口 | 服务 | 说明 |
|------|------|------|
| 6000 | Edge UDP | 机器狗 H.264 推流 |
| 8000 | Cloud HTTP | REST API |
| 80 | ZLM HTTP | HTTP-FLV 播放 |
| 1935 | ZLM RTMP | RTMP 推流/拉流 |
| 554 | ZLM RTSP | RTSP 播放 |

---

## 10. 关键设计亮点

1. **算力分层**：机器狗只推流，Edge 只解码取帧，Cloud 做 AI 检测，职责完全解耦

2. **实时性保障**：Edge `getFrame()` 只保留最新帧 + FFmpeg 低延迟编码 + ZLMediaKit 分发

3. **进程隔离**：YOLO 检测在独立进程运行，避免 Python GIL 阻塞

4. **架构复用**：采用成熟的 FASTAPI 分层架构模板，便于维护和扩展

5. **标准化接口**：REST API + Webhook 标准化设计，便于集成第三方系统

---

## 附录：配置文件示例

### Edge 配置

```yaml
# edge/config.yaml
device_id: "titan-001"
cloud_url: "http://10.18.1.100:8000"

sdk:
  config_path: "astrall_core/configs/robot.yaml"

camera:
  fps: 15
  quality: 90  # JPEG 质量

heartbeat:
  interval: 5  # 秒

command_poll:
  interval: 1  # 秒
```

### Cloud 配置

```yaml
# cloud/config.yaml
server:
  host: "0.0.0.0"
  port: 8000

database:
  type: "sqlite"
  path: "./data/app.db"

yolo:
  model_path: "./models/yolov8n.pt"
  device: "cuda"

zlmediakit:
  url: "http://zlmediakit:80"
  secret: "your-secret-key"
  rtmp_push_url: "rtmp://zlmediakit:1935/live/{device_id}"

logging:
  level: "INFO"
  path: "./logs"
