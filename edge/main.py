import asyncio
from loguru import logger
from edge.core.config import load_config
from edge.core.robot_controller import RobotController
from edge.core.camera_manager import CameraManager
from edge.core.sensor_manager import SensorManager
from edge.comm.http_client import HttpClient


class HeartbeatWorker:
    """心跳工作器：定时向云端发送心跳包以维持在线状态"""

    def __init__(self, http_client: HttpClient, interval: int = 5):
        self.http_client = http_client
        self.interval = interval  # 心跳间隔（秒）
        self._running = False

    async def start(self):
        self._running = True
        while self._running:
            try:
                await self.http_client.send_heartbeat()
            except Exception as e:
                logger.warning(f"Heartbeat failed: {e}")
            await asyncio.sleep(self.interval)

    async def stop(self):
        self._running = False


class CommandFetcher:
    """指令拉取器：定时从云端拉取并执行指令"""

    def __init__(self, http_client: HttpClient, robot: RobotController, interval: int = 1):
        self.http_client = http_client
        self.robot = robot
        self.interval = interval  # 拉取间隔（秒）
        self._running = False

    async def start(self):
        self._running = True
        while self._running:
            try:
                commands = await self.http_client.fetch_commands()
                for cmd in commands:
                    await self._process_command(cmd)
            except Exception as e:
                logger.warning(f"Command fetch failed: {e}")
            await asyncio.sleep(self.interval)

    async def _process_command(self, cmd: dict):
        """解析并执行单条指令"""
        cmd_type = cmd.get("type")
        try:
            if cmd_type == "velocity":
                # 速度控制指令
                self.robot.send_velocity(cmd.get("vx", 0), cmd.get("vy", 0), cmd.get("w", 0))
            elif cmd_type == "mode":
                # 模式切换指令
                mode = cmd.get("mode", "idle")
                if mode == "navigate":
                    goal_x = cmd.get("goal_x", 0)
                    goal_y = cmd.get("goal_y", 0)
                    self.robot.set_goal(goal_x, goal_y)
                elif mode == "mission":
                    waypoints = cmd.get("waypoints", [])
                    self.robot.start_mission(waypoints)
                elif mode == "idle":
                    self.robot.stop()
            elif cmd_type == "stop":
                # 紧急停止指令
                self.robot.emergency_stop()
        except Exception as e:
            logger.error(f"Command execution error: {e}")

    async def stop(self):
        self._running = False


async def main():
    """边缘端主入口：初始化所有组件并启动异步工作器"""
    # 加载配置
    config = load_config("config.yaml")

    # 初始化机器人控制器并连接
    robot = RobotController(config_path=config.sdk.config_path)
    robot.connect()

    # 建立 HTTP 客户端并注册设备
    http_client = HttpClient(config.cloud_url, config.device_id)
    await http_client.connect()

    # 初始化各工作器
    camera = CameraManager(http_client, config.device_id, config.camera, robot)
    sensor = SensorManager(robot, http_client)
    heartbeat = HeartbeatWorker(http_client, config.heartbeat.interval)
    command_fetcher = CommandFetcher(http_client, robot, config.command_poll.interval)

    # 并发启动所有工作器
    workers = [camera, sensor, heartbeat, command_fetcher]
    tasks = [asyncio.create_task(w.start()) for w in workers]

    try:
        await asyncio.gather(*tasks)
    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("Shutting down...")
    finally:
        # 优雅关闭：依次停止所有工作器并释放资源
        for w in workers:
            await w.stop()
        await http_client.close()
        robot.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
