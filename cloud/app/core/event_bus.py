from typing import Callable, Dict, List, Any
import asyncio
from loguru import logger


class EventBus:
    """事件总线：发布/订阅模式的事件通信中心，支持同步和异步处理器"""

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}  # 事件类型 → 处理器列表

    def subscribe(self, event_type: str, handler: Callable) -> None:
        """订阅指定类型的事件"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)
        logger.debug(f"Subscribed to event: {event_type}")

    def unsubscribe(self, event_type: str, handler: Callable) -> None:
        """取消订阅指定类型的事件"""
        if event_type in self._subscribers:
            self._subscribers[event_type].remove(handler)
            logger.debug(f"Unsubscribed from event: {event_type}")

    async def publish(self, event_type: str, **kwargs) -> None:
        """发布事件，依次调用所有订阅了该事件的处理器"""
        if event_type not in self._subscribers:
            return

        handlers = self._subscribers[event_type]
        logger.debug(f"Publishing event: {event_type} to {len(handlers)} handlers")

        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(**kwargs)
                else:
                    handler(**kwargs)
            except Exception as e:
                logger.error(f"Error handling event {event_type}: {e}")


# 全局事件总线单例
event_bus = EventBus()
