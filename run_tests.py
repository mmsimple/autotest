import json
import os
import sys
from pathlib import Path
from typing import List

import pytest

sys.path.append(str(Path(__file__).parent))

from framework.core.test_base import ApiTestBase
from framework.utils.common import logger, get_abs_path
from framework.utils.data_loader import DataLoader

# 尝试从环境变量获取（由 main 函数设置），如果没设置则默认为空，避免 pytest 收集报错
MODULE_NAME = os.getenv("MODULE_NAME", "")


def get_case_files() -> List[Path]:
    """在 Pytest 收集阶段发现用例"""
    if not MODULE_NAME:
        return []

    # 计算绝对路径
    case_root = get_abs_path(DataLoader.get_env("TEST_CASES_ROOT", "tests"))
    module_path = os.path.join(case_root, MODULE_NAME)

    files = []
    if os.path.exists(module_path):
        # 扫描你定义的三个子目录
        for dir_name in ["function_test", "scene_test", "exception_test"]:
            case_dir = os.path.join(module_path, dir_name)
            if os.path.exists(case_dir):
                files.extend(list(Path(case_dir).glob("*.yaml")))

    # 排序保证执行顺序一致
    return sorted(files)


# 关键：在类定义之前就获取列表！
CASE_FILES = get_case_files()


class TestAutoRunner(ApiTestBase):
    """自动测试执行器"""



    @classmethod
    def setup_class(cls):
        """类初始化：只负责加载配置和初始化客户端"""
        # 注意：这里重新获取一遍路径是为了初始化 cls.config 等属性
        cls.module_name = os.getenv("MODULE_NAME", "")
        if not cls.module_name:
            return

        case_root = get_abs_path(DataLoader.get_env("TEST_CASES_ROOT", "tests"))
        cls.module_path = os.path.join(case_root, cls.module_name)

        # 加载配置
        cls._load_module_config()
        # 初始化 API 客户端
        cls._init_api_client()

    @classmethod
    def _load_module_config(cls):
        """加载模块配置"""
        config_path = os.path.join(cls.module_path, "config.yaml")
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置未找到: {config_path}")
        cls.config = DataLoader.load_yaml(config_path)

    # 关键修改：直接使用模块级变量 CASE_FILES
    @pytest.mark.parametrize("case_file", CASE_FILES)
    def test_run_case(self, case_file: Path):
        """执行单个用例文件"""
        logger.info(f"\n===== 执行用例：{case_file.name} =====")
        if not self.api_client:
            self._init_api_client()  # 双重保险

        case_data = DataLoader.load_yaml(str(case_file))

        if isinstance(case_data, list):
            for index, single_case in enumerate(case_data, 1):
                logger.info(f"\n----- 执行第 {index} 条用例 -----")
                print('case_data', single_case)
                self.api_normal_use(single_case)
        # 否则按单条用例处理
        else:
            self.api_normal_use(case_data)

        # self.api_normal_use(case_data)


class TestStatsPlugin:
    # 直接定义类属性，无需 __init__
    total = 0
    passed = 0
    failed = 0
    skipped = 0

    def pytest_runtest_logreport(self, report):
        if report.when == "call":
            self.total += 1
            if report.passed:
                self.passed += 1
            elif report.failed:
                self.failed += 1
            elif report.skipped:
                self.skipped += 1


if __name__ == "__main__":
    # 命令行入口
    if len(sys.argv) < 2:
        print("用法: python run_tests.py <模块名>")
        sys.exit(1)

    target_module = sys.argv[1]

    # 1. 设置环境变量，供上面的 get_case_files 读取
    os.environ["MODULE_NAME"] = target_module

    # 2. 构造 pytest 参数
    # -s: 允许控制台输出日志（解决 WinError 6 句柄错误）
    # -v: 详细模式
    pytest_args = [
        "-v",
        "-s",
        __file__  # 运行当前文件
    ]

    print(f"开始测试模块: {target_module}")

    plugin = TestStatsPlugin()
    pytest.main(pytest_args, plugins=[plugin])

    if plugin.failed == 0:
        status = 'SUCCESS'
    else:
        status = 'FAILURE'

    res = {
        "test_case_status": status,
        "test_case_type": 'smoke',
        "test_case_total_num": plugin.total,
        "test_case_success_num": plugin.passed,
        "test_case_fail_num": plugin.failed
    }

    # print(res)
    print(json.dumps(res, ensure_ascii=False))
