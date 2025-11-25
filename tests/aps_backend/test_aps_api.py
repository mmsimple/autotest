import sys
from pathlib import Path

# 解决模块导入路径问题（根据实际目录层级调整）
project_root = str(Path(__file__).parent.parent.parent)  # 定位到mas_autotest目录
sys.path.append(project_root)

from core.test_base import ApiTestBase

class TestApsBackendApi(ApiTestBase):
    # 配置模块路径和用例目录（关键！必须正确）
    module_path = "tests/aps_backend"  # 模块根路径（包含config.yaml的目录）
    function_dir = "function_test"     # 用例文件所在目录（user_list_case.yaml的位置）

    def test_user_list(self):
        """执行用户列表接口测试用例"""
        self.test_api_normal_use("user_list_case.yaml")  # 传入你的yaml用例文件名