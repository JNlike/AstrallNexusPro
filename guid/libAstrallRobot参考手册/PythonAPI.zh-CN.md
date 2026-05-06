# Astrall Python API 参考文档

> **模块名**：`astrall`
> **导入方式**：`import astrall as al`

---

## 快速开始

> 构建步骤、依赖安装和 `PYTHONPATH` 配置请参考 [README](../docs/README.zh-CN.md) 中的 **构建** 和 **Python 使用** 章节。

```python
import astrall as al

# 从 YAML 配置文件构建完整机器人系统
rt = al.from_config("astrall_core/configs/robot.yaml")

# 传感器数据（numpy 数组）
img = rt.camera().get_frame()          # (H, W, C) uint8
cloud = rt.radar().get_pointcloud()    # (N, 4) float32

# 任务执行
sm = rt.state_machine()
sm.start_mission([al.Point2D(1.0, 0.0), al.Point2D(2.0, 1.0)])
while sm.running():
    sm.update()
```

---

## 数据类型

### `Twist2D` — 二维速度指令

所有属性可读写，支持 `__repr__`。

| 构造方式 | 说明 |
|----------|------|
| `Twist2D()` | 零值初始化 |
| `Twist2D(vx, vy, w)` | 从分量构造 |

| 属性  | 类型    | 默认值 | 说明               |
|-------|---------|--------|--------------------|
| `vx`  | `float` | `0.0`  | x 方向线速度       |
| `vy`  | `float` | `0.0`  | y 方向线速度       |
| `w`   | `float` | `0.0`  | 角速度（弧度/秒）  |

```python
cmd = al.Twist2D(vx=0.5, vy=0.0, w=0.3)
print(cmd)  # Twist2D(vx=0.500000, vy=0.000000, w=0.300000)
```

### `Point2D` — 二维点

所有属性可读写，支持 `__repr__`。

| 构造方式 | 说明 |
|----------|------|
| `Point2D()` | 零值初始化 |
| `Point2D(x, y)` | 从坐标构造 |

| 属性 | 类型    | 默认值 | 说明    |
|------|---------|--------|---------|
| `x`  | `float` | `0.0`  | x 坐标  |
| `y`  | `float` | `0.0`  | y 坐标  |

```python
pt = al.Point2D(1.0, 2.0)
print(pt)  # Point2D(x=1.000000, y=2.000000)
```

### `Pose2D` — 二维位姿

所有属性可读写，支持 `__repr__`。

| 构造方式 | 说明 |
|----------|------|
| `Pose2D()` | 零值初始化 |
| `Pose2D(x, y, theta)` | 从分量构造 |

| 属性     | 类型    | 默认值 | 说明             |
|----------|---------|--------|------------------|
| `x`      | `float` | `0.0`  | x 坐标           |
| `y`      | `float` | `0.0`  | y 坐标           |
| `theta`  | `float` | `0.0`  | 朝向角（弧度）   |

```python
pose = al.Pose2D(1.0, 2.0, 1.57)
```

### `Path` — 有序航点路径

| 属性        | 类型             | 说明             |
|-------------|------------------|------------------|
| `waypoints` | `list[Pose2D]`   | 可读写的航点列表 |

```python
path = al.Path()
path.waypoints = [al.Pose2D(0, 0, 0), al.Pose2D(1, 1, 0)]
```

### `PointXYZI` — 三维点（含强度）

所有属性可读写。

| 属性       | 类型    | 默认值 | 说明       |
|------------|---------|--------|------------|
| `x`        | `float` | `0.0`  | x 坐标     |
| `y`        | `float` | `0.0`  | y 坐标     |
| `z`        | `float` | `0.0`  | z 坐标     |
| `intensity`| `float` | `0.0`  | 反射强度   |

### `ImageFrame` — 原始图像帧

> Python 用户建议直接使用 `Camera.get_frame()`，它返回 `numpy.ndarray`。
> 此类型仅用于底层访问。

| 属性        | 类型    | 说明                         |
|-------------|---------|------------------------------|
| `width`     | `int`   | 图像宽度（像素）             |
| `height`    | `int`   | 图像高度（像素）             |
| `channels`  | `int`   | 颜色通道数                   |
| `data`      | `bytes` | 原始像素数据（行优先，RGB）  |
| `timestamp` | `float` | 采集时间戳（steady clock）   |

### `PointCloud` — 原始点云

> Python 用户建议直接使用 `Radar.get_pointcloud()`，它返回 `numpy.ndarray`。
> 此类型仅用于底层访问。

| 属性     | 类型               | 说明           |
|----------|--------------------|----------------|
| `points` | `list[PointXYZI]`  | 可读写的点列表 |

---

## 枚举类型

### `NavStatus` — 导航状态

| 值                    | 说明         |
|-----------------------|--------------|
| `NavStatus.Idle`      | 无活跃目标   |
| `NavStatus.Running`   | 导航中       |
| `NavStatus.Reached`   | 已到达目标   |
| `NavStatus.Blocked`   | 路径被阻挡   |
| `NavStatus.Failed`    | 导航失败     |

### `RobotState` — 任务状态机状态

| 值                           | 说明       |
|-------------------------------|------------|
| `RobotState.Idle`             | 空闲       |
| `RobotState.Init`             | 初始化中   |
| `RobotState.Navigate`         | 导航中     |
| `RobotState.Inspect`          | 巡检中     |
| `RobotState.ReturnHome`       | 返回起点   |
| `RobotState.Error`            | 错误       |
| `RobotState.EmergencyStop`    | 紧急停止   |

---

## 核心类

### `Runtime` — 运行时入口

从 YAML 配置文件组装所有子系统。Python 用户的推荐入口。

**构造方式**

```python
rt = al.from_config("astrall_core/configs/robot.yaml")
# 等价于：
rt = al.Runtime.from_config("astrall_core/configs/robot.yaml")
```

**方法**

| 方法                         | 返回类型            | 说明               |
|------------------------------|---------------------|--------------------|
| `from_config(config_path)`   | `Runtime`           | 静态方法，从 YAML 构建 |
| `backend()`                  | `Backend`           | 硬件后端           |
| `controller()`               | `Controller`        | 运动控制器         |
| `planner()`                  | `Planner`           | 路径规划器         |
| `navigator()`                | `Navigator`         | 导航协调器         |
| `state_machine()`            | `StateMachine`      | 任务状态机         |
| `camera()`                   | `Camera`            | 摄像头设备         |
| `radar()`                    | `Radar`             | 雷达 / 激光雷达    |

---

### `Backend` — 硬件抽象后端（基类）

所有通信后端的基类，无法在 Python 中直接实例化。

**方法**

| 方法                            | 返回类型 | 说明           |
|---------------------------------|----------|----------------|
| `send_velocity(cmd: Twist2D)`   | `None`   | 发送速度指令   |
| `get_current_pose()`            | `Pose2D` | 获取当前位姿   |
| `stop()`                        | `None`   | 停止运动       |

#### `SimBackend` — 仿真后端

使用单轮运动学模型模拟机器人运动。

```python
sim = al.SimBackend(dt=0.02)
```

| 构造方式 | 说明 |
|----------|------|
| `SimBackend(dt=0.02)` | 指定仿真步长 |

| 方法             | 返回类型  | 说明               |
|------------------|-----------|--------------------|
| `dt()`           | `float`   | 仿真步长（秒）     |
| `last_command()` | `Twist2D` | 最后发送的速度指令 |

#### `RealBackendConfig` — SDK 后端配置

带可读写属性的结构体，传递给 `RealBackend` 构造函数以控制 SDK 连接、订阅频率和控制权。

```python
cfg = al.RealBackendConfig()
cfg.sdk_ip = "10.18.0.200"
cfg.robot_ip = "10.18.0.100"
cfg.imu_frequency_hz = 500
cfg.request_control = True
```

| 属性                    | 类型   | 默认值             | 说明                               |
|-------------------------|--------|--------------------|------------------------------------|
| `sdk_ip`                | `str`  | `"10.18.0.200"`    | SDK 网络 IP（仅诊断用）            |
| `robot_ip`              | `str`  | `"10.18.0.100"`    | 机器人网络 IP（仅诊断用）          |
| `init_timeout_ms`       | `int`  | `60000`            | SDK 初始化超时（毫秒）             |
| `command_timeout_ms`    | `int`  | `20`               | 命令发送超时（毫秒）               |
| `imu_frequency_hz`      | `int`  | `250`              | IMU 订阅频率（Hz）                 |
| `sport_frequency_hz`    | `int`  | `250`              | Sport 状态订阅频率                 |
| `sdk_quaternion_order`  | `str`  | `"xyzw"`           | 四元数分量顺序                     |
| `request_control`       | `bool` | `True`             | 初始化时是否自动请求控制权         |

#### `RealBackend` — SDK 硬件后端

通过 Astrall SDK 与物理机器人通信，管理完整的 SDK 生命周期（初始化、订阅、控制权）。

> 建议通过 `Runtime.from_config()` 构建，确保硬件资源只初始化一次。

```python
# 推荐方式：使用 RealBackendConfig
cfg = al.RealBackendConfig()
real = al.RealBackend(cfg)

# 已弃用的兼容构造方式（串口风格，已无实际意义）
real = al.RealBackend(port="/dev/ttyUSB0", baudrate=115200)
```

| 构造方式 | 说明 |
|----------|------|
| `RealBackend(config: RealBackendConfig)` | SDK 驱动构造 |
| `RealBackend(port="/dev/ttyUSB0", baudrate=115200)` | *已弃用*，仅兼容 |

| 方法         | 返回类型             | 说明                       |
|--------------|----------------------|----------------------------|
| `config()`   | `RealBackendConfig`  | 当前生效的配置             |
| `port()`     | `str`                | 串口路径（仅兼容用）       |
| `baudrate()` | `int`                | 波特率（仅兼容用）         |

---

### `Controller` — 运动控制器

基于 P 控制器驱动机器人到达目标位姿，通过 `Backend` 速度接口执行。

```python
ctrl = al.Controller(backend)
# 或使用自定义参数：
ctrl = al.Controller(backend, max_v=1.0, max_w=1.0,
                     position_tolerance=0.1, angle_tolerance=0.1)
```

| 构造方式 | 说明 |
|----------|------|
| `Controller(backend)` | 默认限速和容差 |
| `Controller(backend, max_v, max_w, position_tolerance, angle_tolerance)` | 自定义参数 |

| 方法                            | 返回类型 | 说明                                       |
|---------------------------------|----------|--------------------------------------------|
| `set_velocity(cmd: Twist2D)`    | `None`   | 直接发送速度指令                           |
| `go_to_pose(target: Pose2D)`    | `bool`   | 向目标移动一步；到达返回 `True`            |
| `stop()`                        | `None`   | 停止运动                                   |

> `go_to_pose` 是单步比例控制器，需在循环中反复调用直到返回 `True`。

---

### `Planner` — 路径规划器（抽象，可继承）

可在 Python 中继承并重写 `plan` 方法以实现自定义规划逻辑。

```python
class MyPlanner(al.Planner):
    def plan(self, start, goal):
        path = al.Path()
        path.waypoints = [al.Pose2D(goal.x, goal.y, 0.0)]
        return path
```

**方法**

| 方法                                    | 返回类型 | 说明               |
|-----------------------------------------|----------|--------------------|
| `plan(start: Pose2D, goal: Point2D)`    | `Path`   | 从起点到目标规划路径 |

#### `StraightLinePlanner` — 直线规划器

在起点与目标之间均匀插值生成直线路径。

```python
planner = al.StraightLinePlanner(waypoint_count=20)
```

| 构造方式 | 说明 |
|----------|------|
| `StraightLinePlanner(waypoint_count=20)` | 设定插值点数 |

| 方法              | 返回类型 | 说明       |
|-------------------|----------|------------|
| `waypoint_count()`| `int`    | 航点数量   |

---

### `Navigator` — 导航协调器

串联 `Planner` 与 `Controller`，沿规划路径跟踪到达目标点。

```python
nav = al.Navigator(planner, controller, backend)
```

| 构造方式 | 说明 |
|----------|------|
| `Navigator(planner, controller, backend)` | 连接规划与控制 |

| 方法                        | 返回类型     | 说明                     |
|-----------------------------|--------------|--------------------------|
| `set_goal(goal: Point2D)`   | `None`       | 设定目标并规划路径       |
| `update()`                  | `NavStatus`  | 执行一步导航，返回状态   |
| `cancel()`                  | `None`       | 取消当前导航             |
| `status()`                  | `NavStatus`  | 查询当前导航状态         |

---

### `StateMachine` — 任务状态机

管理多目标巡检任务，执行以下状态流转：

```
Idle -> Init -> Navigate -> Inspect -> Navigate -> ... -> Idle
```

```python
sm = al.StateMachine(navigator)
```

| 构造方式 | 说明 |
|----------|------|
| `StateMachine(navigator)` | 绑定导航器实例 |

| 方法                                    | 返回类型      | 说明             |
|-----------------------------------------|---------------|------------------|
| `start_mission(route: list[Point2D])`   | `None`        | 启动巡检任务     |
| `update()`                              | `None`        | 推进一个状态步   |
| `running()`                             | `bool`        | 任务是否在运行   |
| `state()`                               | `RobotState`  | 当前机器人状态   |
| `emergency_stop()`                      | `None`        | 紧急停止         |

---

### `Camera` — 摄像头（抽象基类）

摄像头设备的基类，无法直接实例化。

| 方法          | 返回类型         | 说明                                          |
|---------------|------------------|-----------------------------------------------|
| `get_frame()` | `numpy.ndarray`  | 采集一帧图像；shape `(H, W, C)`，dtype `uint8` |

#### `DummyCamera` — 仿真相机

生成随机图像数据，用于测试。

```python
cam = al.DummyCamera(width=640, height=480, channels=3)
```

| 构造方式 | 说明 |
|----------|------|
| `DummyCamera(width=640, height=480, channels=3)` | 随机图像生成器 |

#### `RealCameraConfig` — 真实摄像头配置

传递给 `RealCamera` 的配置结构体，控制 UDP 监听地址和期望帧尺寸。

```python
cfg = al.RealCameraConfig()
cfg.listen_ip = "0.0.0.0"
cfg.listen_port = 6000
cfg.expected_width = 640
cfg.expected_height = 480
cfg.expected_channels = 3
cam = al.RealCamera(cfg)
cam.start()
```

| 属性                 | 类型   | 默认值        | 说明                       |
|----------------------|--------|---------------|----------------------------|
| `listen_ip`          | `str`  | `"0.0.0.0"`   | UDP 监听地址               |
| `listen_port`        | `int`  | `6000`        | UDP 监听端口               |
| `expected_width`     | `int`  | `640`         | 期望解码帧宽度             |
| `expected_height`    | `int`  | `480`         | 期望解码帧高度             |
| `expected_channels`  | `int`  | `3`           | 颜色通道数（RGB=3）        |

#### `RealCamera` — SDK 真实摄像头

通过 UDP（默认 `0.0.0.0:6000`）接收 H.264 视频流，使用 FFmpeg 解码后，
通过 `get_frame()` 提供最新的 RGB 帧。

> 构建时需开启 `ASTRALL_ENABLE_FFMPEG=ON`。未启用 FFmpeg 时，`start()` 返回
> `False`，`get_frame()` 返回零初始化的占位帧。

```python
cfg = al.RealCameraConfig()
cam = al.RealCamera(cfg)
if not cam.start():
    print("FFmpeg 不可用或 UDP 绑定失败")
frame = cam.get_frame()  # numpy array (480, 640, 3) uint8 RGB
cam.stop()
```

| 构造方式 | 说明 |
|----------|------|
| `RealCamera(config: RealCameraConfig)` | 使用配置创建 |

| 方法            | 返回类型 | 说明                                                               |
|-----------------|----------|--------------------------------------------------------------------|
| `start()`       | `bool`   | 打开 UDP 监听并启动解码线程；FFmpeg 不可用或绑定失败时返回 `False` |
| `stop()`        | `None`   | 停止解码线程并释放 FFmpeg 资源                                     |
| `is_running()`  | `bool`   | 接收线程是否在运行                                                 |

---

### `Radar` — 雷达 / 激光雷达（抽象基类）

点云设备的基类，无法直接实例化。

> 生产环境的 LiDAR 数据（Nav2、FAST-LIO、ROS2 代价地图）必须来自外部 LiDAR
> 驱动或厂商 SDK。此接口仅用于仿真。

| 方法               | 返回类型         | 说明                                                              |
|--------------------|------------------|-------------------------------------------------------------------|
| `get_pointcloud()` | `numpy.ndarray`  | `(N, 4)` float32，列为 `[x, y, z, intensity]`                    |

#### `DummyRadar` — 仿真雷达

生成随机点云数据，用于测试。

```python
radar = al.DummyRadar(point_count=1024)
```

| 构造方式 | 说明 |
|----------|------|
| `DummyRadar(point_count=1024)` | 随机点云生成器 |

---

## YAML 配置参考

`Runtime.from_config()` 读取的 YAML 文件结构如下：

```yaml
robot:
  backend: sim          # "sim" 或 "real"

backend:
  sim:
    dt: 0.02
  real:
    sdk_ip: 10.18.0.200
    robot_ip: 10.18.0.100
    init_timeout_ms: 60000
    command_timeout_ms: 20
    imu_frequency_hz: 250
    sport_frequency_hz: 250
    sdk_quaternion_order: xyzw
    request_control: true

controller:
  max_v: 1.0
  max_w: 1.0
  position_tolerance: 0.1
  angle_tolerance: 0.1

planner:
  type: straight_line
  waypoint_count: 20

camera:
  type: dummy           # "dummy" 或 "real"
  width: 640
  height: 480
  channels: 3
  # 真实摄像头模式（需要 ASTRALL_ENABLE_FFMPEG=ON）：
  # SDK 订阅 CAMERA_RGB 触发机器人向 Edge 6000 端口推送 H264 码流，
  # RealCamera 通过 FFmpeg 在本地解码并输出 RGB 帧。
  # type: real
  # listen_ip: "0.0.0.0"
  # listen_port: 6000

radar:
  type: dummy
  point_count: 1024
```

---

## 使用示例

### 巡检任务

```python
import astrall as al

rt = al.from_config("astrall_core/configs/robot.yaml")

sm = rt.state_machine()
sm.start_mission([
    al.Point2D(1.0, 0.0),
    al.Point2D(2.0, 1.0),
    al.Point2D(0.0, 0.0),
])

while sm.running():
    sm.update()

print("最终状态:", sm.state())
print("最终位姿:", rt.backend().get_current_pose())
```

### 单目标导航

```python
nav = rt.navigator()
nav.set_goal(al.Point2D(5.0, 3.0))

while nav.status() == al.NavStatus.Running:
    nav.update()

print("导航状态:", nav.status())
```

### 直接速度控制

```python
backend = rt.backend()
backend.send_velocity(al.Twist2D(vx=1.0, vy=0.0, w=0.5))
# ...
backend.stop()
```

### 传感器数据采集

```python
import numpy as np

img = rt.camera().get_frame()        # (480, 640, 3) uint8
cloud = rt.radar().get_pointcloud()  # (1024, 4) float32

gray = img.mean(axis=2)
xy = cloud[:, :2]  # 仅取 x, y 坐标
```

### 真实机器人 SDK 后端

```python
import astrall as al

# 方式一：通过 YAML 配置（推荐）
rt = al.from_config("astrall_core/configs/robot.yaml")  # YAML 中设 backend: real

# 方式二：手动构建
cfg = al.RealBackendConfig()
cfg.sdk_ip = "10.18.0.200"
cfg.robot_ip = "10.18.0.100"
cfg.imu_frequency_hz = 500
cfg.request_control = True
real = al.RealBackend(cfg)
```

### 真实摄像头视频流

> SDK 触发机器人通过 UDP 推送 H264 视频流。`RealCamera` 通过 FFmpeg 在本地
> 解码并通过 `get_frame()` 输出 RGB 帧。如需云端播放，可同时使用外部
> ffmpeg → ZLMediaKit 管道推流。

#### 传输架构

```
机器人 (10.18.0.100)
  │ SDK 订阅 CAMERA_RGB → 触发 H264 码流推送
  │ UDP H264 :6000
  ▼
Edge (10.18.0.200)
  ├─ RealCamera (libAstrallRobot)
  │    │ FFmpeg 打开 udp://0.0.0.0:6000
  │    │ 解码 H264 → RGB24 numpy 数组
  │    ▼
  │  Python AI / OpenCV（本地推理）
  │
  └─ ffmpeg 子进程（可选，用于云端推流）
       │ -i udp://0.0.0.0:6000 -c copy -f rtsp rtsp://cloud_zlm:5554/live/{device_id}
       ▼
     ZLMediaKit (Cloud)
       │ 输出 WebRTC / HLS / RTSP
       ▼
     浏览器 / 远程 AI 推理
```

#### SDK 侧配置

YAML 中 `camera.type: real` 时，SDK 订阅 `CAMERA_RGB` 话题触发机器人向 Edge 的 6000 端口推送 H264 码流。`RealCamera` 在本地通过 FFmpeg 打开 UDP 监听端口，在后台线程中解码 H264 流，通过 `get_frame()` 提供最新的 RGB 帧。

```yaml
camera:
  type: real               # 订阅 CAMERA_RGB，触发推流
  listen_ip: "0.0.0.0"     # UDP 监听地址（默认 0.0.0.0）
  listen_port: 6000         # UDP 监听端口（默认 6000）
  width: 640
  height: 480
  channels: 3
```

> **注意**：同一时刻只有一个消费者可以绑定 UDP 6000 端口。如果需要同时使用
> 本地解码（`RealCamera`）和云端推流（ffmpeg → ZLMediaKit），请考虑使用组播
> 或端口分流方案，或将云端管道运行在单独的端口上。

#### Python 直接调用

```python
import astrall as al

# 通过 Runtime（推荐）
rt = al.from_config("astrall_core/configs/robot.yaml")  # camera.type: real
frame = rt.camera().get_frame()  # (480, 640, 3) uint8 RGB

# 手动构建
cfg = al.RealCameraConfig()
cfg.listen_port = 6000
cam = al.RealCamera(cfg)
cam.start()
frame = cam.get_frame()
cam.stop()
```

#### 云端推流（可选）

如需云端播放，可使用外部 ffmpeg 子进程转发码流：

```yaml
stream:
  mode: "ffmpeg"
  ffmpeg_path: "ffmpeg"
  rtsp_push_url: "rtsp://cloud_zlm:5554/live/titan-001"
  udp_url: "udp://0.0.0.0:6000"
  reconnect_delay: 2.0
```

#### 启停控制

SDK 模式下，ffmpeg 不自动启动。Cloud 通过命令通道控制 Edge 的推流：

```python
# Cloud API 启动推流
POST /api/v1/devices/{device_id}/stream  {"action": "start"}

# Cloud API 停止推流
POST /api/v1/devices/{device_id}/stream  {"action": "stop"}
```

Edge 收到命令后启停 ffmpeg 子进程。ffmpeg 使用 `-c copy`（不重编码），仅将 UDP H264 裸流重封装为 RTSP 推送到 ZLMediaKit，CPU 开销极低。

#### 播放端

ZLMediaKit 收到 RTSP 推流后，提供多种协议播放：

| 协议 | URL 格式 | 用途 |
|------|---------|------|
| WebRTC | `http://{zlm_host}:{zlm_http}/index/api/webrtc?app=live&stream={device_id}&type=play` | 浏览器低延迟播放 |
| HLS | `http://{zlm_host}:{zlm_http}/live/{device_id}.m3u8` | 兼容性播放 |
| RTSP | `rtsp://{zlm_host}:5554/live/{device_id}` | AI 推理 / OpenCV 取帧 |

### 自定义规划器

```python
class ArcPlanner(al.Planner):
    def plan(self, start, goal):
        path = al.Path()
        n = 30
        for i in range(n + 1):
            t = i / n
            x = start.x + (goal.x - start.x) * t
            y = start.y + (goal.y - start.y) * t
            path.waypoints.append(al.Pose2D(x, y, 0.0))
        return path

planner = ArcPlanner()
nav = al.Navigator(planner, rt.controller(), rt.backend())
```

### 紧急停止

```python
sm = rt.state_machine()
sm.start_mission([al.Point2D(10.0, 10.0)])

for _ in range(50):
    sm.update()

sm.emergency_stop()
assert sm.state() == al.RobotState.EmergencyStop
```
