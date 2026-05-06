from typing import List, Dict
from loguru import logger
import asyncio


class CommandQueueManager:
    """指令队列管理器：维护每个设备的待执行指令队列"""

    def __init__(self):
        self.queues: Dict[str, List[dict]] = {}  # device_id → 指令列表
        self._lock = asyncio.Lock()                # 异步锁，保证并发安全

    async def enqueue_command(self, device_id: str, command: dict) -> None:
        """将指令加入指定设备的队列"""
        async with self._lock:
            if device_id not in self.queues:
                self.queues[device_id] = []
            self.queues[device_id].append(command)
            logger.debug(f"Enqueued command for {device_id}: {command}")

    async def dequeue_commands(self, device_id: str) -> List[dict]:
        """取出并清空指定设备的所有待执行指令"""
        async with self._lock:
            commands = self.queues.get(device_id, [])
            self.queues[device_id] = []  # 清空队列
            logger.debug(f"Dequeued {len(commands)} commands for {device_id}")
            return commands

    async def get_queue_size(self, device_id: str) -> int:
        """获取指定设备的待执行指令数量"""
        async with self._lock:
            return len(self.queues.get(device_id, []))
