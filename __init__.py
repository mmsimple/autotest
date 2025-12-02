# 对外暴露核心类，方便用户导入
from framework.core.test_base import ApiTestBase
from framework.core.data_comparator import DataComparator
from framework.utils.data_loader import DataLoader
from framework.utils.db_adapter import DatabaseAdapter

__all__ = [
    "ApiTestBase",  # 核心测试基类（用户主要使用）
    "DataComparator",  # 数据对比工具
    "DataLoader",  # 数据加载工具
    "DatabaseAdapter"  # 数据库适配器
]

__version__ = "1.0.0"