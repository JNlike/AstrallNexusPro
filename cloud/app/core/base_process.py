"""
多进程基类

提供多进程任务的抽象基类 BaseProcess，用于在独立进程中执行持续性任务。
通过 multiprocessing.Queue 进行进程间通信，通过 multiprocessing.Event 控制优雅停止。

进程生命周期：
    1. 创建实例（配置队列、停止事件）
    2. 调用 start() 启动子进程
    3. run() 在子进程中循环调用 _process()
    4. 收到停止信号后退出循环
    5. 调用 on_stop() 完成清理
"""
from __future__ import annotations

import multiprocessing
from abc import abstractmethod
from typing import Any, Optional

from loguru import logger


class BaseProcess(multiprocessing.Process):
    """多进程任务的抽象基类。

    Attributes:
        _input_queue:  输入消息队列（外部 → 进程）
        _output_queue: 输出消息队列（进程 → 外部）
        _stop_event:   停止事件
        _running:      运行状态标志
    """

    def __init__(
        self,
        input_queue: Optional[multiprocessing.Queue] = None,
        output_queue: Optional[multiprocessing.Queue] = None,
        stop_event: Optional[multiprocessing.Event] = None,
        name: Optional[str] = None,
    ):
        super().__init__(name=name or "BaseProcess", daemon=True)
        self._input_queue = input_queue
        self._output_queue = output_queue
        self._stop_event = stop_event or multiprocessing.Event()
        self._running = False

    @property
    def running(self) -> bool:
        return self._running

    def run(self) -> None:
        """进程主入口：循环调用 _process()，异常不中断，收到停止信号后退出。"""
        self._running = True
        self.on_start()
        try:
            while not self._stop_event.is_set():
                try:
                    self._process()
                except Exception as e:
                    self.on_error(e)
        except (KeyboardInterrupt, SystemExit):
            # 收到信号中断时正常退出，执行 on_stop 清理
            pass
        finally:
            self._running = False
            self.on_stop()

    @abstractmethod
    def _process(self) -> None:
        """每轮循环执行的处理逻辑，子类必须实现。"""
        ...

    def stop(self) -> None:
        """通知进程停止（优雅退出，等当前 _process() 完成后退出）。"""
        self._stop_event.set()

    def send_message(self, data: Any) -> None:
        """通过输出队列向外部发送消息。"""
        if self._output_queue is not None:
            self._output_queue.put(data)

    def receive_message(self, timeout: float = 0.1) -> Any | None:
        """从输入队列接收外部消息，超时返回 None。"""
        if self._input_queue is None:
            return None
        try:
            return self._input_queue.get(timeout=timeout)
        except Exception:
            return None

    def on_start(self) -> None:
        """进程启动钩子，子类可重写。"""
        logger.info(f"Process {self.name} started")

    def on_stop(self) -> None:
        """进程停止钩子，子类可重写。"""
        logger.info(f"Process {self.name} stopped")

    def on_error(self, error: Exception) -> None:
        """异常处理钩子，默认仅记录日志不中断循环。"""
        logger.error(f"Process {self.name} error: {error}")
