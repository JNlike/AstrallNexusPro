import asyncio
import time
from shared.schemas import IMUData, RobotStatus
from edge.core.robot_controller import RobotController


class SensorManager:
    """传感器管理器：定时采集机器人状态和 IMU 数据并上报云端"""

    def __init__(self, robot: RobotController, http_client):
        self.robot = robot
        self.http_client = http_client
        self._running = False

    async def _sensor_loop(self):
        """传感器数据采集循环，每 0.5 秒采集一次"""
        while self._running:
            try:
                # 获取机器人状态并上报
                status = self.robot.get_status()
                pose = self.robot.get_pose()

                await self.http_client.upload_status(status)

                nav_status = self.robot.get_nav_status()
                state = self.robot.get_state()

                # 构造 IMU 数据并上报（加速度使用静态默认值，偏航角取自位姿）
                if nav_status:
                    imu_data = IMUData(
                        accel_x=0.0,
                        accel_y=0.0,
                        accel_z=9.81,
                        gyro_x=0.0,
                        gyro_y=0.0,
                        gyro_z=0.0,
                        roll=0.0,
                        pitch=0.0,
                        yaw=pose["theta"],
                    )
                    await self.http_client.upload_imu(imu_data)

            except Exception:
                pass

            await asyncio.sleep(0.5)

    async def start(self) -> None:
        """启动传感器采集循环"""
        self._running = True
        await self._sensor_loop()

    async def stop(self) -> None:
        """停止传感器采集"""
        self._running = False
