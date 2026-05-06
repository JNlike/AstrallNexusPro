"""
UDP 帧接收器 - 模拟 SDK 解码出的帧数据

用法:
    1. 发送端推流 (例如 ffmpeg):
       ffmpeg -re -i video.mp4 -f rawvideo -pix_fmt bgr24 -s 640x480 udp://127.0.0.1:6000

    2. 本脚本监听 UDP 端口，解码为 numpy 帧并上传到 cloud

    python -m edge.udp_camera_source --device-id titan-001 --port 6000
"""

import argparse
import asyncio
import socket
import struct
import time
import cv2
import numpy as np
from loguru import logger


FRAME_WIDTH = 640
FRAME_HEIGHT = 480
FRAME_SIZE = FRAME_WIDTH * FRAME_HEIGHT * 3  # bgr24
MTU = 65507
HEADER_SIZE = 12  # seq(4) + index(4) + total(4)


class UDPFrameReceiver:
    def __init__(self, port: int, device_id: str, cloud_url: str,
                 width: int = 640, height: int = 480,
                 fps: int = 15, quality: int = 80, upload_every: int = 3):
        self.port = port
        self.device_id = device_id
        self.cloud_url = cloud_url
        self.width = width
        self.height = height
        self.frame_size = width * height * 3
        self.fps = fps
        self.quality = quality
        self.upload_every = upload_every
        self._sock = None
        self._running = False
        self._frame_count = 0
        self._http_client = None

    def _init_socket(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        self._sock.bind(("0.0.0.0", self.port))
        self._sock.settimeout(2.0)
        logger.info(f"[UDP] Listening on port {self.port}, frame size={self.width}x{self.height}")

    def _recv_frame_raw(self) -> np.ndarray | None:
        """接收一帧完整的 rawvideo bgr24 数据"""
        buf = bytearray()
        expected = self.frame_size
        while len(buf) < expected:
            remaining = expected - len(buf)
            chunk_size = min(remaining, MTU)
            try:
                data = self._sock.recv(chunk_size)
                if not data:
                    return None
                buf.extend(data)
            except socket.timeout:
                return None
        return np.frombuffer(bytes(buf[:expected]), dtype=np.uint8).reshape(
            (self.height, self.width, 3)
        )

    def _recv_frame_packetized(self) -> np.ndarray | None:
        """接收分片封装的帧（带 seq/index/total 头）"""
        chunks: dict[int, bytes] = {}
        total_chunks = None
        frame_seq = None
        deadline = time.time() + 2.0

        while time.time() < deadline:
            try:
                data = self._sock.recv(MTU + HEADER_SIZE)
            except socket.timeout:
                return None

            if len(data) < HEADER_SIZE:
                continue

            seq, idx, total = struct.unpack("!III", data[:HEADER_SIZE])
            payload = data[HEADER_SIZE:]

            if frame_seq is None:
                frame_seq = seq
                total_chunks = total
                chunks = {}

            if seq != frame_seq:
                chunks = {idx: payload}
                frame_seq = seq
                total_chunks = total
                continue

            chunks[idx] = payload

            if len(chunks) == total_chunks:
                raw = b"".join(chunks[i] for i in range(total_chunks))
                if len(raw) >= self.frame_size:
                    return np.frombuffer(raw[:self.frame_size], dtype=np.uint8).reshape(
                        (self.height, self.width, 3)
                    )
                return None

        return None

    def _recv_frame_auto(self) -> np.ndarray | None:
        """自动检测帧格式：尝试 packetized，回退 raw"""
        try:
            data = self._sock.recv(MTU + HEADER_SIZE)
        except socket.timeout:
            return None

        if len(data) >= HEADER_SIZE:
            seq, idx, total = struct.unpack("!III", data[:HEADER_SIZE])
            if total > 1 and total < 10000 and idx < total:
                self._sock.settimeout(0.5)
                chunks = {idx: data[HEADER_SIZE:]}
                frame_seq = seq
                try:
                    while len(chunks) < total:
                        d = self._sock.recv(MTU + HEADER_SIZE)
                        if len(d) < HEADER_SIZE:
                            continue
                        s, i, t = struct.unpack("!III", d[:HEADER_SIZE])
                        if s == frame_seq:
                            chunks[i] = d[HEADER_SIZE:]
                except socket.timeout:
                    pass
                self._sock.settimeout(2.0)

                if len(chunks) == total:
                    raw = b"".join(chunks[i] for i in range(total))
                    if len(raw) >= self.frame_size:
                        return np.frombuffer(raw[:self.frame_size], dtype=np.uint8).reshape(
                            (self.height, self.width, 3)
                        )

        buf = bytearray(data)
        while len(buf) < self.frame_size:
            try:
                remaining = self.frame_size - len(buf)
                buf.extend(self._sock.recv(min(remaining, MTU)))
            except socket.timeout:
                return None

        return np.frombuffer(bytes(buf[:self.frame_size]), dtype=np.uint8).reshape(
            (self.height, self.width, 3)
        )

    def _encode_jpeg(self, frame: np.ndarray) -> bytes:
        h, w = frame.shape[:2]
        if w != self.width or h != self.height:
            frame = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        _, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), self.quality])
        return buf.tobytes()

    async def _init_http(self):
        import httpx
        self._http_client = httpx.AsyncClient(base_url=self.cloud_url, timeout=30.0)
        try:
            await self._http_client.post(f"/api/v1/devices/{self.device_id}/register")
            logger.info(f"[UDP] Device {self.device_id} registered")
        except Exception as e:
            logger.warning(f"[UDP] Register failed: {e}")

    async def _upload_frame(self, jpeg: bytes):
        try:
            resp = await self._http_client.post(
                f"/api/v1/ingest/{self.device_id}/frame",
                content=jpeg,
                headers={"Content-Type": "image/jpeg"},
            )
            if resp.status_code != 200:
                logger.warning(f"[UDP] Frame upload failed: {resp.status_code}")
        except Exception as e:
            logger.warning(f"[UDP] Upload error: {e}")

    async def _heartbeat_loop(self):
        while self._running:
            try:
                await self._http_client.post(
                    f"/api/v1/ingest/{self.device_id}/heartbeat",
                    json={"device_id": self.device_id, "timestamp": time.time()},
                )
            except Exception:
                pass
            await asyncio.sleep(5)

    async def _status_loop(self):
        while self._running:
            try:
                await self._http_client.post(
                    f"/api/v1/ingest/{self.device_id}/status",
                    json={
                        "device_id": self.device_id,
                        "battery": 100.0,
                        "mode": "inspect",
                        "pose_x": 0.0,
                        "pose_y": 0.0,
                        "pose_theta": 0.0,
                    },
                )
            except Exception:
                pass
            await asyncio.sleep(1)

    async def run(self):
        self._running = True
        self._init_socket()
        await self._init_http()

        heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        status_task = asyncio.create_task(self._status_loop())

        logger.info(f"[UDP] Starting capture loop, upload_every={self.upload_every}")

        try:
            while self._running:
                frame = self._recv_frame_auto()
                if frame is None:
                    continue

                self._frame_count += 1
                jpeg = self._encode_jpeg(frame)

                if self._frame_count % self.upload_every == 0:
                    await self._upload_frame(jpeg)
                    logger.debug(f"[UDP] Frame {self._frame_count} uploaded, jpeg={len(jpeg)} bytes")
                else:
                    logger.trace(f"[UDP] Frame {self._frame_count} captured, skipped upload")

        except KeyboardInterrupt:
            logger.info("[UDP] Stopped by user")
        finally:
            self._running = False
            heartbeat_task.cancel()
            status_task.cancel()
            self._sock.close()
            if self._http_client:
                await self._http_client.aclose()
            logger.info(f"[UDP] Done. Total frames captured: {self._frame_count}")


def main():
    parser = argparse.ArgumentParser(description="UDP Camera Source - 模拟 SDK 帧数据")
    parser.add_argument("--device-id", default="titan-001", help="设备 ID")
    parser.add_argument("--port", type=int, default=6000, help="UDP 监听端口")
    parser.add_argument("--cloud-url", default="http://localhost:8000", help="Cloud 服务地址")
    parser.add_argument("--width", type=int, default=640, help="帧宽度")
    parser.add_argument("--height", type=int, default=480, help="帧高度")
    parser.add_argument("--fps", type=int, default=15, help="预期帧率")
    parser.add_argument("--quality", type=int, default=80, help="JPEG 编码质量")
    parser.add_argument("--upload-every", type=int, default=3, help="每 N 帧上传一次")
    args = parser.parse_args()

    receiver = UDPFrameReceiver(
        port=args.port,
        device_id=args.device_id,
        cloud_url=args.cloud_url,
        width=args.width,
        height=args.height,
        fps=args.fps,
        quality=args.quality,
        upload_every=args.upload_every,
    )

    asyncio.run(receiver.run())


if __name__ == "__main__":
    main()
