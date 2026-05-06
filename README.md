# AstrallNexus

泰坦四足机器狗管控平台

## 项目结构

```
AstrallNexus/
├── edge/              # 边缘端
├── cloud/             # 云端服务
├── web/               # 前端页面
├── shared/            # 共享定义
├── deploy/            # 部署配置
└── guid/              # 项目文档
```

## 快速开始

### 环境要求

- Python 3.10+
- pip

### 安装依赖

```bash
# 安装云端依赖
cd cloud
pip install -r requirements.txt

# 安装边缘端依赖
cd edge
pip install -r requirements.txt
```

### 启动服务

```bash
# 启动云端服务
# cd cloud
python -m cloud.app.main

# 启动边缘端（另一个终端）
# cd edge
python -m edge.main
```

### 访问前端

打开浏览器访问 `http://localhost:8000` 或直接打开 `web/index.html`。

## API 接口

### 设备管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/devices` | 获取设备列表 |（web → Cloud）
| GET | `/api/v1/devices/{id}` | 获取设备详情 |（web → Cloud）
| GET | `/api/v1/devices/{id}/status` | 获取设备实时状态 |（web → Cloud）
| POST | `/api/v1/devices/{id}/register` | 注册设备 | （Edge → Cloud）

### 命令下发（Cloud → Edge）

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/v1/devices/{id}/command` | 下发命令 |
| POST | `/api/v1/devices/{id}/command/velocity` | 速度控制 |
| POST | `/api/v1/devices/{id}/command/mode` | 模式切换 |
| POST | `/api/v1/devices/{id}/command/stop` | 紧急停止 |

### 数据上报（Edge → Cloud）

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/v1/ingest/{id}/frame` | 上报摄像头帧 |
| POST | `/api/v1/ingest/{id}/imu` | 上报 IMU 数据 |
| POST | `/api/v1/ingest/{id}/status` | 上报设备状态 |
| POST | `/api/v1/ingest/{id}/heartbeat` | 心跳上报 |
| GET | `/api/v1/ingest/{id}/commands` | 拉取待执行命令 |

## 技术栈

- **后端**: FastAPI + Uvicorn
- **数据库**: SQLModel + SQLite
- **前端**: 原生 HTML/CSS/JS
- **日志**: Loguru

## License

MIT