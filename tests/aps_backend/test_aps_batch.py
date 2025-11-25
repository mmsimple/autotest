import sys
from pathlib import Path
import pytest

# 解决模块导入路径
sys.path.append(str(Path(__file__).parent.parent.parent.parent))
from core.test_base import ApiTestBase
from utils.common import logger


# mas_autotest/tests/aps_backend/test_aps_batch.py
class TestApsBatch(ApiTestBase):
    module_path = "tests/aps_backend"
    function_dir = ["function_test", "scene_test", "exception_test"]  # 多目录

    @classmethod
    def setup_class(cls):
        super().setup_class()
        # 扫描所有目录下的用例文件（调用基类新增的方法）
        self.case_files = self.scan_all_case_files()  # 这里改为实例属性，避免类属性共享问题

# 动态生成测试方法：适配多目录下的用例文件
# 注意：使用实例方法扫描目录，而非类属性（因为需要依赖 module_path 和 function_dir 配置）
def generate_test_methods():
    """动态生成测试方法（适配多目录）"""
    def test_method_template(self, case_file):
        """单个用例文件的执行模板"""
        case_file_name = case_file.name
        logger.info(f"开始执行用例文件：{case_file_name}")
        # 加载该文件下的所有场景（传入完整文件路径）
        scenarios = self.load_multi_case(case_file)
        for scenario in scenarios:
            self.run_single_scenario(scenario)
    
    # 为每个用例文件绑定独立的测试方法
    test_instance = TestApsBatch()  # 临时实例，用于扫描目录
    test_instance.setup_class()  # 初始化配置（加载 config + 登录）
    for idx, case_file in enumerate(test_instance.case_files):
        # 测试方法名：test_目录名_文件名（避免重复，如 test_function_test_mrp_calc_cases）
        dir_name = case_file.parent.name  # 用例所在目录名（如 function_test）
        file_name = case_file.stem  # 文件名（如 mrp_calc_cases）
        test_method_name = f"test_{dir_name}_{file_name}"

        # 闭包传递 case_file，避免循环变量问题
        def create_test(case):
            def test_method(self):
                test_method_template(self, case)
            return test_method

        # 绑定到测试类
        setattr(TestApsBatch, test_method_name, create_test(case_file))

# 执行动态生成测试方法
generate_test_methods()

# 可选：用例过滤逻辑不变
@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    for item in items[:]:
        if "draft" in item.name:
            items.remove(item)
            logger.info(f"跳过用例：{item.name}")