import sys
from pathlib import Path
from loguru import logger


def setup_logger(level: str = "INFO", log_path: str = "./logs") -> None:
    """配置日志系统：同时输出到控制台和按日期轮转的日志文件"""
    Path(log_path).mkdir(parents=True, exist_ok=True)

    # 移除默认处理器
    logger.remove()

    # 控制台输出
    logger.add(
        sys.stdout,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=level,
    )

    # 文件输出（按天轮转，保留 7 天）
    logger.add(
        f"{log_path}/app_{{time:YYYY-MM-DD}}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=level,
        rotation="1 day",
        retention="7 days",
    )
