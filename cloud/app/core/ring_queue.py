"""
环形队列

基于 multiprocessing.Queue 的有界环形队列，满时自动丢弃最旧的消息。
适用于实时检测等场景：消费端跟不上时不阻塞生产端，自动丢弃过期数据。

注意：在 Windows spawn 模式下，此对象会随 Process 一起被 pickle 序列化。
内部的 multiprocessing.Queue 支持跨进程序列化（重建为同一底层队列的代理），
因此 RingQueue 作为包装类也能正确传递给子进程。
"""
import multiprocessing


class RingQueue:
    """有界环形队列，满时丢弃队头。

    与 multiprocessing.Queue 的区别：
        - multiprocessing.Queue(maxsize=N)：满时 put() 阻塞
        - RingQueue(maxsize=N)：满时丢弃最旧元素，put() 永不阻塞
    """

    def __init__(self, maxsize: int = 200):
        self._maxsize = maxsize
        self._queue = multiprocessing.Queue(maxsize=maxsize)

    def __getstate__(self):
        """支持 pickle 序列化（Windows spawn 模式需要）。"""
        return self._maxsize, self._queue

    def __setstate__(self, state):
        """支持 pickle 反序列化。"""
        self._maxsize, self._queue = state

    def put(self, item) -> None:
        """入队，满时丢弃队头再入队。"""
        try:
            self._queue.put_nowait(item)
        except Exception:
            # 队列满 → 丢弃最旧的一条 → 重新入队
            try:
                self._queue.get_nowait()
            except Exception:
                pass
            try:
                self._queue.put_nowait(item)
            except Exception:
                pass

    def get(self, timeout: float = None):
        """出队（阻塞），超时抛异常。"""
        if timeout is not None:
            return self._queue.get(timeout=timeout)
        return self._queue.get()

    def get_nowait(self):
        """非阻塞出队，空时抛异常。"""
        return self._queue.get_nowait()

    def empty(self) -> bool:
        return self._queue.empty()

    def full(self) -> bool:
        return self._queue.full()

    def qsize(self) -> int:
        return self._queue.qsize()
