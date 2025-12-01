import logging
import os
from pathlib import Path
from typing import Optional

# 配置日志
def init_logger(name: str = "api_auto_framework", log_file: Optional[str] = None) -> logging.Logger:
    """初始化日志配置"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    logger.addHandler(console_handler)
    
    # 文件处理器（可选）
    if log_file:
        log_path = Path(log_file).parent
        log_path.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
        ))
        logger.addHandler(file_handler)
    
    return logger

# 全局日志实例
logger = init_logger()

def get_abs_path(relative_path: str) -> str:
    """相对路径基于项目根目录（mas_autotest_project）"""
    if Path(relative_path).is_absolute():
        return relative_path
    # 从当前文件定位到项目根目录（根据实际层级调整）
    project_root = Path(__file__).parent.parent.parent
    return str(project_root / relative_path)