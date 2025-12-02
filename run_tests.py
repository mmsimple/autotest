import sys
import pytest
from pathlib import Path
from typing import List
from framework.core.test_base import ApiTestBase
from framework.utils.common import logger, get_abs_path
from framework.utils.data_loader import DataLoader
import os


sys.path.append(str(Path(__file__).parent))

# 关键：测试类名以 Test 开头（符合 pytest 规范）
class TestAutoRunner(ApiTestBase):
    """自动测试执行器：通过参数化执行用例文件"""
    # 类属性存储用例文件列表（pytest 扫描时可见）
    case_files: List[Path] = []
    module_name: str = ""  # 从命令行接收的模块名

    @classmethod
    def setup_class(cls):
        """类初始化：在 pytest 执行前加载用例文件"""
        cls.module_name = os.getenv("MODULE_NAME")
        if not Path(cls.module_path).exists():
            raise FileNotFoundError(f"模块目录不存在：{cls.module_path}")
        
        # 初始化路径和配置
        cls.case_root = get_abs_path(DataLoader.get_env("TEST_CASES_ROOT", "tests"))
        cls.module_path = Path(cls.case_root) / cls.module_name

        print(f"模块目录：{cls.module_name}")
        cls.function_dir = ["function_test", "scene_test", "exception_test"]
        
        # 加载配置和初始化客户端
        cls._load_module_config()
        cls._init_api_client()
        
        # 发现用例文件并赋值给类属性（供参数化使用）
        cls.case_files = cls.discover_cases()

        print(f"用例文件列表：{cls.case_files}")
        
        #logger.info(f"共发现 {len(cls.case_files)} 个用例文件")

    @classmethod
    def _load_module_config(cls):
        """加载模块配置（复用原有逻辑）"""
        config_path = Path(cls.module_path) / "config.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"模块配置文件不存在：{config_path}")
        cls.config = DataLoader.load_yaml(str(config_path))
        logger.info(f"加载模块配置：{config_path}")

    @classmethod
    def discover_cases(cls) -> List[Path]:
        """发现用例文件（复用原有逻辑）"""
        module_path = Path(cls.module_path)
        if not module_path.exists():
            raise FileNotFoundError(f"模块目录不存在：{module_path}")
        
        case_files = []
        for dir_name in cls.function_dir:
            case_dir = module_path / dir_name
            if case_dir.exists():
                case_files.extend(case_dir.glob("*.yaml"))
        
        if not case_files:
            raise ValueError(f"模块 {cls.module_name} 下未找到用例文件")
        return case_files

    # 关键：参数化装饰器引用类属性 case_files
    @pytest.mark.parametrize("case_file", case_files)
    def test_run_case(self, case_file: Path):
        """执行单个用例文件（pytest 可识别的测试方法）"""
        logger.info(f"\n===== 执行用例：{case_file.name} =====")
        case_data = DataLoader.load_yaml(str(case_file))
        self.test_api_normal_use(case_data)  # 复用基类的执行逻辑

if __name__ == "__main__":
    if len(sys.argv) != 2:
        logger.error("请指定模块名：python run_tests.py [模块名]")
        sys.exit(1)
    module_name = sys.argv[1]
    print("开始执行测试...", sys.argv[1])
    os.environ["MODULE_NAME"] = module_name
    # 关键：在 pytest 运行前设置模块名（类属性可见）
    TestAutoRunner.module_name = sys.argv[1]
    
    # 执行 pytest 时指定当前文件，确保测试类被扫描
    sys.argv = [sys.argv[0], __file__, "-v", "--html=report.html"]
    pytest.main(sys.argv)