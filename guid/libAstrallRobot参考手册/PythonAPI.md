# Astrall Python API Reference

> **Module**: `astrall`
> **Import**: `import astrall as al`

---

## Quick Start

> For build instructions, dependency installation, and `PYTHONPATH` setup, see
> the [README](../README.md) — **Build** and **Python Usage** sections.

```python
import astrall as al

# Build a full robot system from YAML config
rt = al.from_config("astrall_core/configs/robot.yaml")

# Sensor data (numpy arrays)
img = rt.camera().get_frame()          # (H, W, C) uint8
cloud = rt.radar().get_pointcloud()    # (N, 4) float32

# Mission execution
sm = rt.state_machine()
sm.start_mission([al.Point2D(1.0, 0.0), al.Point2D(2.0, 1.0)])
while sm.running():
    sm.update()
```

---

## Data Types

### `Twist2D` — 2D Velocity Command

All properties are read-write. Has a `__repr__`.

| Constructor | Description |
|-------------|-------------|
| `Twist2D()` | Zero-initialized |
| `Twist2D(vx, vy, w)` | From components |

| Property | Type     | Default | Description      |
|----------|----------|---------|------------------|
| `vx`     | `float`  | `0.0`   | Linear velocity in x |
| `vy`     | `float`  | `0.0`   | Linear velocity in y |
| `w`      | `float`  | `0.0`   | Angular velocity (rad/s) |

```python
cmd = al.Twist2D(vx=0.5, vy=0.0, w=0.3)
print(cmd)  # Twist2D(vx=0.500000, vy=0.000000, w=0.300000)
```

### `Point2D` — 2D Point

All properties are read-write. Has a `__repr__`.

| Constructor | Description |
|-------------|-------------|
| `Point2D()` | Zero-initialized |
| `Point2D(x, y)` | From coordinates |

| Property | Type     | Default | Description  |
|----------|----------|---------|--------------|
| `x`      | `float`  | `0.0`   | X coordinate |
| `y`      | `float`  | `0.0`   | Y coordinate |

```python
pt = al.Point2D(1.0, 2.0)
print(pt)  # Point2D(x=1.000000, y=2.000000)
```

### `Pose2D` — 2D Pose

All properties are read-write. Has a `__repr__`.

| Constructor | Description |
|-------------|-------------|
| `Pose2D()` | Zero-initialized |
| `Pose2D(x, y, theta)` | From components |

| Property | Type     | Default | Description        |
|----------|----------|---------|--------------------|
| `x`      | `float`  | `0.0`   | X coordinate       |
| `y`      | `float`  | `0.0`   | Y coordinate       |
| `theta`  | `float`  | `0.0`   | Heading (radians)  |

```python
pose = al.Pose2D(1.0, 2.0, 1.57)
```

### `Path` — Ordered Waypoints

| Property    | Type           | Description        |
|-------------|----------------|--------------------|
| `waypoints` | `list[Pose2D]` | Read-write waypoint list |

```python
path = al.Path()
path.waypoints = [al.Pose2D(0, 0, 0), al.Pose2D(1, 1, 0)]
```

### `PointXYZI` — 3D Point with Intensity

All properties are read-write.

| Property    | Type     | Default | Description          |
|-------------|----------|---------|----------------------|
| `x`         | `float`  | `0.0`   | X coordinate         |
| `y`         | `float`  | `0.0`   | Y coordinate         |
| `z`         | `float`  | `0.0`   | Z coordinate         |
| `intensity` | `float`  | `0.0`   | Reflection intensity |

### `ImageFrame` — Raw Image Frame

> Python users should prefer `Camera.get_frame()` which returns a `numpy.ndarray`
> directly. This type is exposed for low-level access only.

| Property   | Type     | Description                        |
|------------|----------|------------------------------------|
| `width`    | `int`    | Image width in pixels              |
| `height`   | `int`    | Image height in pixels             |
| `channels` | `int`    | Number of color channels           |
| `data`     | `bytes`  | Raw pixel data (row-major, RGB)    |
| `timestamp`| `float`  | Capture timestamp (steady clock)   |

### `PointCloud` — Raw Point Cloud

> Python users should prefer `Radar.get_pointcloud()` which returns a
> `numpy.ndarray` directly. This type is exposed for low-level access only.

| Property | Type              | Description |
|----------|-------------------|-------------|
| `points` | `list[PointXYZI]` | Read-write point list |

---

## Enumerations

### `NavStatus` — Navigation Status

| Value               | Description        |
|---------------------|--------------------|
| `NavStatus.Idle`    | No active goal     |
| `NavStatus.Running` | Navigating         |
| `NavStatus.Reached` | Goal reached       |
| `NavStatus.Blocked` | Path blocked       |
| `NavStatus.Failed`  | Navigation failed  |

### `RobotState` — Mission State Machine State

| Value                      | Description        |
|----------------------------|--------------------|
| `RobotState.Idle`          | Idle               |
| `RobotState.Init`          | Initializing       |
| `RobotState.Navigate`      | Navigating         |
| `RobotState.Inspect`       | Inspecting         |
| `RobotState.ReturnHome`    | Returning home     |
| `RobotState.Error`         | Error              |
| `RobotState.EmergencyStop` | Emergency stop     |

---

## Core Classes

### `Runtime` — Top-level Entry Point

Assembles all subsystems from a YAML config file. The preferred entry point for
Python users.

**Construction**

```python
rt = al.from_config("astrall_core/configs/robot.yaml")
# Equivalent:
rt = al.Runtime.from_config("astrall_core/configs/robot.yaml")
```

**Methods**

| Method                     | Returns              | Description              |
|----------------------------|----------------------|--------------------------|
| `from_config(config_path)` | `Runtime`            | Static. Build from YAML  |
| `backend()`                | `Backend`            | Hardware backend         |
| `controller()`             | `Controller`         | Motion controller        |
| `planner()`                | `Planner`            | Path planner             |
| `navigator()`              | `Navigator`          | Navigation coordinator   |
| `state_machine()`          | `StateMachine`       | Mission state machine    |
| `camera()`                 | `Camera`             | Camera device            |
| `radar()`                  | `Radar`              | Radar / LiDAR device     |

---

### `Backend` — Hardware Abstraction (Base Class)

Base class for all communication backends. Cannot be instantiated directly from
Python.

**Methods**

| Method                         | Returns  | Description        |
|--------------------------------|----------|--------------------|
| `send_velocity(cmd: Twist2D)`  | `None`   | Send velocity command |
| `get_current_pose()`           | `Pose2D` | Get current robot pose |
| `stop()`                       | `None`   | Stop all motion    |

#### `SimBackend` — Simulation Backend

Simulates robot motion using unicycle kinematics.

```python
sim = al.SimBackend(dt=0.02)
```

| Constructor | Description |
|-------------|-------------|
| `SimBackend(dt=0.02)` | Create with simulation timestep |

| Method           | Returns   | Description               |
|------------------|-----------|---------------------------|
| `dt()`           | `float`   | Simulation timestep (s)   |
| `last_command()` | `Twist2D` | Last sent velocity command |

#### `RealBackendConfig` — SDK Backend Configuration

Configuration struct with read-write properties. Pass to the `RealBackend`
constructor to control SDK connection, subscription frequencies, and control
authority.

```python
cfg = al.RealBackendConfig()
cfg.sdk_ip = "10.18.0.200"
cfg.robot_ip = "10.18.0.100"
cfg.imu_frequency_hz = 500
cfg.request_control = True
```

| Property               | Type   | Default           | Description                          |
|------------------------|--------|-------------------|--------------------------------------|
| `sdk_ip`               | `str`  | `"10.18.0.200"`   | SDK network IP (diagnostic only)     |
| `robot_ip`             | `str`  | `"10.18.0.100"`   | Robot network IP (diagnostic only)   |
| `init_timeout_ms`      | `int`  | `60000`           | SDK initialization timeout (ms)      |
| `command_timeout_ms`   | `int`  | `20`              | Command send timeout (ms)            |
| `imu_frequency_hz`     | `int`  | `250`             | IMU subscription frequency (Hz)      |
| `sport_frequency_hz`   | `int`  | `250`             | Sport state subscription frequency   |
| `sdk_quaternion_order` | `str`  | `"xyzw"`          | Quaternion component order           |
| `request_control`      | `bool` | `True`            | Auto-request control authority on init |

#### `RealBackend` — SDK Hardware Backend

Communicates with the physical robot via the Astrall SDK. Owns the full SDK
lifecycle (init, subscriptions, control authority).

> Prefer `Runtime.from_config()` so hardware handles are opened exactly once.

```python
# Preferred: use RealBackendConfig
cfg = al.RealBackendConfig()
real = al.RealBackend(cfg)

# Deprecated compatibility constructor (serial-style, no longer meaningful)
real = al.RealBackend(port="/dev/ttyUSB0", baudrate=115200)
```

| Constructor | Description |
|-------------|-------------|
| `RealBackend(config: RealBackendConfig)` | SDK-backed constructor |
| `RealBackend(port="/dev/ttyUSB0", baudrate=115200)` | *Deprecated.* Compatibility only |

| Method       | Returns              | Description                    |
|--------------|----------------------|--------------------------------|
| `config()`   | `RealBackendConfig`  | Active configuration           |
| `port()`     | `str`                | Serial port (compat only)      |
| `baudrate()` | `int`                | Baud rate (compat only)        |

---

### `Controller` — Motion Controller

P-controller that drives the robot toward a target pose. Operates on the
`Backend` velocity interface.

```python
ctrl = al.Controller(backend)
# Or with custom tuning parameters:
ctrl = al.Controller(backend, max_v=1.0, max_w=1.0,
                     position_tolerance=0.1, angle_tolerance=0.1)
```

| Constructor | Description |
|-------------|-------------|
| `Controller(backend)` | Default limits and tolerances |
| `Controller(backend, max_v, max_w, position_tolerance, angle_tolerance)` | Custom tuning |

| Method                        | Returns | Description                                    |
|-------------------------------|---------|------------------------------------------------|
| `set_velocity(cmd: Twist2D)`  | `None`  | Send velocity command directly                 |
| `go_to_pose(target: Pose2D)`  | `bool`  | One step toward target; `True` when reached    |
| `stop()`                      | `None`  | Stop motion                                    |

> `go_to_pose` is a single-step proportional controller. Call it in a loop
> until it returns `True`.

---

### `Planner` — Path Planner (Abstract)

Can be subclassed in Python to implement custom planning logic.

```python
class MyPlanner(al.Planner):
    def plan(self, start, goal):
        path = al.Path()
        path.waypoints = [al.Pose2D(goal.x, goal.y, 0.0)]
        return path
```

**Methods**

| Method                               | Returns | Description                  |
|--------------------------------------|---------|------------------------------|
| `plan(start: Pose2D, goal: Point2D)` | `Path`  | Plan a path from start to goal |

#### `StraightLinePlanner` — Straight-line Planner

Interpolates evenly spaced waypoints along a straight line.

```python
planner = al.StraightLinePlanner(waypoint_count=20)
```

| Constructor | Description |
|-------------|-------------|
| `StraightLinePlanner(waypoint_count=20)` | Set number of interpolation points |

| Method              | Returns | Description          |
|---------------------|---------|----------------------|
| `waypoint_count()`  | `int`   | Number of waypoints  |

---

### `Navigator` — Navigation Coordinator

Connects a `Planner` and `Controller` to track a planned path to a goal point.

```python
nav = al.Navigator(planner, controller, backend)
```

| Constructor | Description |
|-------------|-------------|
| `Navigator(planner, controller, backend)` | Wire up planning and control |

| Method                     | Returns     | Description                     |
|----------------------------|-------------|---------------------------------|
| `set_goal(goal: Point2D)`  | `None`      | Set target and compute path     |
| `update()`                 | `NavStatus` | Execute one navigation step     |
| `cancel()`                 | `None`      | Cancel current navigation       |
| `status()`                 | `NavStatus` | Query current navigation status |

---

### `StateMachine` — Mission State Machine

Manages multi-goal inspection missions with state transitions:

```
Idle -> Init -> Navigate -> Inspect -> Navigate -> ... -> Idle
```

```python
sm = al.StateMachine(navigator)
```

| Constructor | Description |
|-------------|-------------|
| `StateMachine(navigator)` | Bind to a navigator instance |

| Method                              | Returns       | Description                |
|-------------------------------------|---------------|----------------------------|
| `start_mission(route: list[Point2D])` | `None`      | Start a mission            |
| `update()`                          | `None`        | Advance one state step     |
| `running()`                         | `bool`        | Whether a mission is active |
| `state()`                           | `RobotState`  | Current robot state        |
| `emergency_stop()`                  | `None`        | Trigger emergency stop     |

---

### `Camera` — Camera (Abstract)

Base class for camera devices. Cannot be instantiated directly.

| Method        | Returns         | Description                                        |
|---------------|-----------------|----------------------------------------------------|
| `get_frame()` | `numpy.ndarray` | Capture frame; shape `(H, W, C)`, dtype `uint8`   |

#### `DummyCamera` — Simulated Camera

Generates random image data for testing.

```python
cam = al.DummyCamera(width=640, height=480, channels=3)
```

| Constructor | Description |
|-------------|-------------|
| `DummyCamera(width=640, height=480, channels=3)` | Random image generator |

#### `RealCameraConfig` — Real Camera Configuration

Configuration struct for `RealCamera`. Controls the UDP listener and expected
frame dimensions.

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

| Property            | Type   | Default       | Description                          |
|---------------------|--------|---------------|--------------------------------------|
| `listen_ip`         | `str`  | `"0.0.0.0"`   | UDP listen address                   |
| `listen_port`       | `int`  | `6000`        | UDP listen port                      |
| `expected_width`    | `int`  | `640`         | Expected decoded frame width         |
| `expected_height`   | `int`  | `480`         | Expected decoded frame height        |
| `expected_channels` | `int`  | `3`           | Expected color channels (RGB=3)      |

#### `RealCamera` — SDK-backed Camera

Receives H.264 video over UDP (default `0.0.0.0:6000`), decodes it via FFmpeg,
and exposes the latest RGB frame through `get_frame()`.

> Requires `ASTRALL_ENABLE_FFMPEG=ON` at build time. Without FFmpeg, `start()`
> returns `False` and `get_frame()` returns a zero-initialized placeholder.

```python
cfg = al.RealCameraConfig()
cam = al.RealCamera(cfg)
if not cam.start():
    print("FFmpeg unavailable or UDP bind failed")
    # fallback logic
frame = cam.get_frame()  # numpy array (480, 640, 3) uint8 RGB
cam.stop()
```

| Constructor | Description |
|-------------|-------------|
| `RealCamera(config: RealCameraConfig)` | Create with configuration |

| Method        | Returns  | Description                                                       |
|---------------|----------|-------------------------------------------------------------------|
| `start()`     | `bool`   | Open UDP listener and start decode thread. `False` if FFmpeg unavailable or bind fails |
| `stop()`      | `None`   | Stop decode thread and release FFmpeg resources                   |
| `is_running()`| `bool`   | Whether the receive thread is active                              |

---

### `Radar` — Radar / LiDAR (Abstract)

Base class for point cloud devices. Cannot be instantiated directly.

> Production LiDAR data for Nav2, FAST-LIO, and ROS2 costmaps must come from an
> external LiDAR driver or vendor SDK. This interface is for simulation only.

| Method             | Returns         | Description                                                       |
|--------------------|-----------------|-------------------------------------------------------------------|
| `get_pointcloud()` | `numpy.ndarray` | `(N, 4)` float32, columns `[x, y, z, intensity]`                 |

#### `DummyRadar` — Simulated Radar

Generates random point cloud data for testing.

```python
radar = al.DummyRadar(point_count=1024)
```

| Constructor | Description |
|-------------|-------------|
| `DummyRadar(point_count=1024)` | Random point cloud generator |

---

## YAML Configuration Reference

`Runtime.from_config()` reads a YAML file with the following structure:

```yaml
robot:
  backend: sim          # "sim" or "real"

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
  type: dummy           # "dummy" or "real"
  width: 640
  height: 480
  channels: 3
  # Real camera mode (requires ASTRALL_ENABLE_FFMPEG=ON):
  # The robot pushes H264 over UDP to Edge port 6000 after SDK subscribes
  # to CAMERA_RGB. RealCamera decodes frames locally via FFmpeg.
  # type: real
  # listen_ip: "0.0.0.0"
  # listen_port: 6000

radar:
  type: dummy
  point_count: 1024
```

---

## Usage Examples

### Inspection Mission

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

print("Final state:", sm.state())
print("Final pose:", rt.backend().get_current_pose())
```

### Single-goal Navigation

```python
nav = rt.navigator()
nav.set_goal(al.Point2D(5.0, 3.0))

while nav.status() == al.NavStatus.Running:
    nav.update()

print("Status:", nav.status())
```

### Direct Velocity Control

```python
backend = rt.backend()
backend.send_velocity(al.Twist2D(vx=1.0, vy=0.0, w=0.5))
# ...
backend.stop()
```

### Sensor Data Acquisition

```python
import numpy as np

img = rt.camera().get_frame()        # (480, 640, 3) uint8
cloud = rt.radar().get_pointcloud()  # (1024, 4) float32

gray = img.mean(axis=2)
xy = cloud[:, :2]
```

### Real Robot with SDK Backend

```python
import astrall as al

# Option 1: via YAML config (recommended)
rt = al.from_config("astrall_core/configs/robot.yaml")  # set backend: real in YAML

# Option 2: manual construction
cfg = al.RealBackendConfig()
cfg.sdk_ip = "10.18.0.200"
cfg.robot_ip = "10.18.0.100"
cfg.imu_frequency_hz = 500
cfg.request_control = True
real = al.RealBackend(cfg)
```

### Real Camera Video Stream

> The SDK triggers the robot to push H264 video over UDP. `RealCamera` decodes
> frames locally via FFmpeg and exposes them through `get_frame()`. For cloud
> streaming, an external ffmpeg → ZLMediaKit pipeline can also be used in
> parallel.

#### Transmission Architecture

```
Robot (10.18.0.100)
  │ SDK subscribes to CAMERA_RGB → triggers H264 stream push
  │ UDP H264 :6000
  ▼
Edge (10.18.0.200)
  ├─ RealCamera (libAstrallRobot)
  │    │ FFmpeg opens udp://0.0.0.0:6000
  │    │ Decodes H264 → RGB24 numpy array
  │    ▼
  │  Python AI / OpenCV  (local inference)
  │
  └─ ffmpeg subprocess (optional, for cloud streaming)
       │ -i udp://0.0.0.0:6000 -c copy -f rtsp rtsp://cloud_zlm:5554/live/{device_id}
       ▼
     ZLMediaKit (Cloud)
       │ outputs WebRTC / HLS / RTSP
       ▼
     Browser / Remote AI Inference
```

#### SDK Configuration

When `camera.type: real` is set in YAML, the SDK subscribes to the `CAMERA_RGB` topic
to trigger the robot to push H264 to Edge port 6000. `RealCamera` opens a local FFmpeg
UDP listener on port 6000, decodes the H264 stream in a background thread, and provides
the latest RGB frame via `get_frame()`.

```yaml
camera:
  type: real               # subscribe to CAMERA_RGB, trigger stream push
  listen_ip: "0.0.0.0"     # UDP listen address (default: 0.0.0.0)
  listen_port: 6000         # UDP listen port (default: 6000)
  width: 640
  height: 480
  channels: 3
```

> **Note**: Only one consumer can bind to UDP port 6000 at a time. If you need
> both local decoding (`RealCamera`) and cloud streaming (ffmpeg → ZLMediaKit),
> consider using a multicast or port-splitting solution, or running the cloud
> pipeline on a separate port.

#### Direct Python Usage

```python
import astrall as al

# Via Runtime (recommended)
rt = al.from_config("astrall_core/configs/robot.yaml")  # camera.type: real
frame = rt.camera().get_frame()  # (480, 640, 3) uint8 RGB

# Manual construction
cfg = al.RealCameraConfig()
cfg.listen_port = 6000
cam = al.RealCamera(cfg)
cam.start()
frame = cam.get_frame()
cam.stop()
```

#### Edge Cloud Streaming (Optional)

If cloud playback is needed, an external ffmpeg subprocess can repush the stream:

```yaml
stream:
  mode: "ffmpeg"
  ffmpeg_path: "ffmpeg"
  rtsp_push_url: "rtsp://cloud_zlm:5554/live/titan-001"
  udp_url: "udp://0.0.0.0:6000"
  reconnect_delay: 2.0
```

#### Start / Stop Control

In SDK mode, ffmpeg does not auto-start. Cloud controls Edge streaming via the command
channel:

```python
# Cloud API — start streaming
POST /api/v1/devices/{device_id}/stream  {"action": "start"}

# Cloud API — stop streaming
POST /api/v1/devices/{device_id}/stream  {"action": "stop"}
```

Edge starts/stops the ffmpeg subprocess upon receiving commands. ffmpeg uses `-c copy`
(no re-encoding), only repackaging the raw H264 UDP stream into RTSP for ZLMediaKit,
with minimal CPU overhead.

#### Playback

Once ZLMediaKit receives the RTSP push, it serves multiple protocols:

| Protocol | URL Format | Use Case |
|----------|-----------|----------|
| WebRTC | `http://{zlm_host}:{zlm_http}/index/api/webrtc?app=live&stream={device_id}&type=play` | Low-latency browser playback |
| HLS | `http://{zlm_host}:{zlm_http}/live/{device_id}.m3u8` | Compatibility playback |
| RTSP | `rtsp://{zlm_host}:5554/live/{device_id}` | AI inference / OpenCV frame capture |

### Custom Planner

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

### Emergency Stop

```python
sm = rt.state_machine()
sm.start_mission([al.Point2D(10.0, 10.0)])

for _ in range(50):
    sm.update()

sm.emergency_stop()
assert sm.state() == al.RobotState.EmergencyStop
```
