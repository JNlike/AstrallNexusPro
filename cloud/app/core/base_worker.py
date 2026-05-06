"""
后台工作线程基类

提供后台定时执行任务的工作线程抽象基类 BaseWorker。
以守护线程方式运行，按指定间隔循环执行子类定义的任务。
适合轻量级 I/O 任务（如数据库写入、状态检查等）。
"""
from __future__ import annotations

import threading
from abc import abstractmethod
from typing import Optional

from loguru import logger


class BaseWorker(threading.Thread):
    """后台定时执行任务的工作线程抽象基类。

    Attributes:
        _interval:    执行间隔（秒）
        _stop_event:  停止事件
        _running:     运行状态标志
    """

    def __init__(
        self,
        name: str,
        interval: float = 2.0,
    ):
        super().__init__(name=name, daemon=True)
        self._interval = interval
        self._stop_event = threading.Event()
        self._running = False
        self._logger = logger.bind(worker=name)

    @property
    def running(self) -> bool:
        return self._running

    def run(self) -> None:
        """线程主入口：循环调用 _execute()，每次执行后等待指定间隔。"""
        self._running = True
        self.on_start()
        try:
            while not self._stop_event.is_set():
                try:
                    self._execute()
                except Exception as e:
                    self.on_error(e)
                self._stop_event.wait(self._interval)
        finally:
            self._running = False
            self.on_stop()

    @abstractmethod
    def _execute(self) -> None:
        """每轮循环执行的任务逻辑，子类必须实现。"""
        ...

    def stop(self) -> None:
        """通知线程停止。"""
        self._stop_event.set()

    def on_start(self) -> None:
        """线程启动钩子。"""
        self._logger.info(f"Worker {self.name} started")

    def on_stop(self) -> None:
        """线程停止钩子。"""
        self._logger.info(f"Worker {self.name} stopped")

    def on_error(self, error: Exception) -> None:
        """异常处理钩子，默认仅记录日志不中断循环。"""
        self._logger.error(f"Worker {self.name} error: {error}")
