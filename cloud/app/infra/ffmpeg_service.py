import asyncio
import subprocess
from loguru import logger
from cloud.app.config import settings


class FFmpegService:
    """FFmpeg 服务：管理 RTMP 推流子进程，将原始 BGR 帧编码推流到 ZLMediaKit"""

    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        self.ffmpeg_path = ffmpeg_path  # FFmpeg 可执行文件路径
        self._processes = {}            # device_id → subprocess.Popen 实例

    def start_rtmp_pusher_sync(self, device_id: str) -> bool:
        """同步方式启动 RTMP 推流子进程"""
        rtmp_url = settings.zlm.rtmp_push_url.format(device_id=device_id)

        # FFmpeg 命令：rawvideo BGR24 → H.264 编码 → FLV 容器 → RTMP 推流
        cmd = [
            self.ffmpeg_path,
            "-f", "rawvideo",
            "-pixel_format", "bgr24",
            "-video_size", "640x480",
            "-framerate", "15",
            "-i", "-",
            "-c:v", "libx264",
            "-preset", "ultrafast",       # 编码预设：最快速度
            "-tune", "zerolatency",       # 零延迟调优
            "-g", "15",                    # 关键帧间隔
            "-keyint_min", "15",
            "-crf", "28",                  # 恒定质量因子
            "-f", "flv",
            rtmp_url
        ]

        try:
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,       # 通过管道输入帧数据
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._processes[device_id] = process
            logger.info(f"Started RTMP pusher for device {device_id} to {rtmp_url}")
            return True
        except Exception as e:
            logger.error(f"Failed to start RTMP pusher for {device_id}: {type(e).__name__}: {e}")
            return False

    async def start_rtmp_pusher(self, device_id: str) -> bool:
        """异步方式启动 RTMP 推流子进程"""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self.start_rtmp_pusher_sync, device_id)

    def get_stdin(self, device_id):
        """获取指定设备推流进程的标准输入管道"""
        process = self._processes.get(device_id)
        if process and process.poll() is None:
            return process.stdin
        return None

    def write_frame_sync(self, device_id: str, frame_bytes: bytes) -> bool:
        """同步方式向推流进程写入一帧数据"""
        process = self._processes.get(device_id)
        if not process or process.poll() is not None:
            return False
        try:
            process.stdin.write(frame_bytes)
            process.stdin.flush()
            return True
        except (BrokenPipeError, Exception):
            return False

    async def push_frame(self, device_id: str, frame_bytes: bytes) -> bool:
        """异步方式推送一帧数据，进程退出时自动重启"""
        process = self._processes.get(device_id)
        if not process or process.poll() is not None:
            if process and process.poll() is not None:
                logger.warning(f"FFmpeg process for {device_id} exited, restarting...")
                del self._processes[device_id]
                await self.start_rtmp_pusher(device_id)
                process = self._processes.get(device_id)
                if not process:
                    return False

        try:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, self._write_frame, process.stdin, frame_bytes)
            return True
        except Exception as e:
            logger.error(f"Failed to push frame for {device_id}: {e}")
            return False

    @staticmethod
    def _write_frame(stdin, frame_bytes: bytes):
        """向 FFmpeg 标准输入写入帧数据"""
        try:
            stdin.write(frame_bytes)
            stdin.flush()
        except BrokenPipeError:
            raise RuntimeError("FFmpeg stdin pipe broken")
        except Exception as e:
            raise RuntimeError(f"FFmpeg write error: {e}")

    def stop_pusher_sync(self, device_id: str) -> None:
        """同步方式停止推流进程"""
        process = self._processes.pop(device_id, None)
        if not process:
            return
        try:
            process.stdin.close()
            process.wait(timeout=5)
            logger.info(f"Stopped RTMP pusher for {device_id}")
        except Exception as e:
            logger.error(f"Failed to stop RTMP pusher for {device_id}: {e}")
            process.kill()
        finally:
            try:
                process.wait(timeout=3)
            except Exception:
                pass

    async def stop_pusher(self, device_id: str) -> None:
        """异步方式停止推流进程"""
        self.stop_pusher_sync(device_id)

    def is_pusher_running(self, device_id: str) -> bool:
        """检查指定设备的推流进程是否在运行"""
        process = self._processes.get(device_id)
        return process is not None and process.poll() is None

    def cleanup(self) -> None:
        """停止所有推流进程并清理资源。"""
        for device_id in list(self._processes.keys()):
            try:
                self.stop_pusher_sync(device_id)
            except Exception:
                pass
        self._processes.clear()
        logger.info("FFmpegService cleaned up all pushers")
