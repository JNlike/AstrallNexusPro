import time
from typing import Optional
from shared.schemas import IMUData, RobotStatus


class RobotController:
    """机器人控制器：封装 Astrall SDK，提供运动控制、导航、状态查询等接口"""

    def __init__(self, config_path: str = ""):
        self.config_path = config_path
        self._connected = False
        self._runtime = None        # SDK 运行时实例
        self._backend = None        # 底层驱动后端
        self._controller = None     # 运动控制器
        self._navigator = None      # 导航器
        self._state_machine = None  # 状态机
        self._mock_camera = None    # 模拟摄像头（SDK 不可用时使用）

    def connect(self) -> None:
        """连接机器人 SDK，初始化各子模块（后端、控制器、导航器、状态机）"""
        try:
            import astrall as al
            self._runtime = al.from_config(self.config_path)
            self._backend = self._runtime.backend()
            self._controller = self._runtime.controller()
            self._navigator = self._runtime.navigator()
            self._state_machine = self._runtime.state_machine()
        except ImportError:
            from loguru import logger
            logger.warning("astrall module not found, running in mock mode")
        except Exception as e:
            self._connected = False
            raise RuntimeError(f"Failed to connect to robot: {e}")
        self._connected = True

    def disconnect(self) -> None:
        """断开与机器人的连接，释放所有 SDK 实例"""
        self._connected = False
        self._runtime = None
        self._backend = None
        self._controller = None
        self._navigator = None
        self._state_machine = None

    def send_velocity(self, vx: float, vy: float, w: float) -> None:
        """发送速度控制指令"""
        if not self._connected or not self._backend:
            raise RuntimeError("Robot not connected")
        import astrall as al
        cmd = al.Twist2D(vx=vx, vy=vy, w=w)
        self._backend.send_velocity(cmd)

    def go_to_pose(self, x: float, y: float, theta: float) -> bool:
        """导航到指定位姿（位置 + 朝向）"""
        if not self._connected or not self._controller:
            raise RuntimeError("Robot not connected")
        import astrall as al
        target = al.Pose2D(x=x, y=y, theta=theta)
        return self._controller.go_to_pose(target)

    def set_goal(self, x: float, y: float) -> None:
        """设置导航目标点"""
        if not self._connected or not self._navigator:
            raise RuntimeError("Robot not connected")
        import astrall as al
        goal = al.Point2D(x=x, y=y)
        self._navigator.set_goal(goal)

    def start_mission(self, waypoints: list) -> None:
        """启动多航点任务"""
        if not self._connected or not self._state_machine:
            raise RuntimeError("Robot not connected")
        import astrall as al
        points = [al.Point2D(x=wp[0], y=wp[1]) for wp in waypoints]
        self._state_machine.start_mission(points)

    def emergency_stop(self) -> None:
        """紧急停止"""
        if not self._connected or not self._state_machine:
            raise RuntimeError("Robot not connected")
        self._state_machine.emergency_stop()

    def stop(self) -> None:
        """正常停止运动"""
        if self._connected and self._backend:
            self._backend.stop()

    def get_pose(self) -> dict:
        """获取当前位姿（x, y, theta），未连接时返回零值"""
        if not self._connected or not self._backend:
            return {"x": 0.0, "y": 0.0, "theta": 0.0}
        pose = self._backend.get_current_pose()
        return {"x": pose.x, "y": pose.y, "theta": pose.theta}

    def get_state(self) -> str:
        """获取当前状态机状态"""
        if not self._connected or not self._state_machine:
            return "idle"
        state = self._state_machine.state()
        return str(state)

    def get_nav_status(self) -> str:
        """获取导航状态"""
        if not self._connected or not self._navigator:
            return "idle"
        status = self._navigator.status()
        return str(status)

    def get_status(self) -> RobotStatus:
        """获取机器人完整状态（用于上报云端）"""
        pose = self.get_pose()
        state = self.get_state()
        return RobotStatus(
            device_id="titan-001",
            timestamp=time.time(),
            mode=state,
            battery=100.0,
            velocity_vx=0.0,
            velocity_vy=0.0,
            velocity_w=0.0,
            pose_x=pose["x"],
            pose_y=pose["y"],
            pose_theta=pose["theta"],
            imu=None,
        )

    @property
    def runtime(self):
        """SDK 运行时实例"""
        return self._runtime

    @property
    def backend(self):
        """底层驱动后端"""
        return self._backend

    @property
    def controller(self):
        """运动控制器"""
        return self._controller

    @property
    def navigator(self):
        """导航器"""
        return self._navigator

    @property
    def state_machine(self):
        """状态机"""
        return self._state_machine

    @property
    def camera(self):
        """摄像头实例（优先 SDK 摄像头，不可用时回退到模拟摄像头）"""
        if self._runtime:
            return self._runtime.camera()
        if self._mock_camera is None:
            from edge.core.mock_camera import MockCamera
            self._mock_camera = MockCamera()
        return self._mock_camera

    @property
    def connected(self) -> bool:
        """是否已连接"""
        return self._connected
