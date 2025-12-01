# mas_autotest/run_tests.py
import sys
import pytest
from pathlib import Path
from typing import List
from framework.core.test_base import ApiTestBase
from framework.utils.common import logger, get_abs_path
from framework.utils.data_loader import DataLoader

# 解决模块导入路径
sys.path.append(str(Path(__file__).parent))

class AutoTestRunner(ApiTestBase):
    """自动测试执行器：通过模块名动态加载用例"""
    def __init__(self, module_name: str):
        self.module_name = module_name
        # 从环境变量或配置获取外部用例根目录（复用之前的路径管理）
        self.case_root = get_abs_path(DataLoader.get_env("TEST_CASES_ROOT", "tests"))

        print(f"用例根目录：{self.case_root}")

        # 模块对应的用例目录（外部目录结构：test_cases/[module_name]/）
        self.module_path = str(Path(self.case_root) / module_name)
        # 默认用例子目录（可从配置读取）
        self.function_dir = ["function_test", "scene_test", "exception_test"]
        super().__init__()

    def _load_module_config(self):
        """加载模块的config.yaml配置（必须优先执行）"""
        config_path = Path(self.module_path) / "config.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"模块配置文件不存在：{config_path}，请检查模块目录")
        
        # 加载配置并保存到实例属性
        self.config = DataLoader.load_yaml(str(config_path))
        logger.info(f"成功加载模块{self.module_name}的配置：{config_path}")



    def discover_cases(self) -> List[Path]:
        """发现模块下所有YAML用例文件"""
        module_path = Path(self.module_path)
        if not module_path.exists():
            raise FileNotFoundError(f"模块用例目录不存在：{module_path}")
        
        case_files = []
        for dir_name in self.function_dir:
            case_dir = module_path / dir_name
            if case_dir.exists():
                case_files.extend(case_dir.glob("*.yaml"))
        
        if not case_files:
            raise ValueError(f"模块{self.module_name}下未找到YAML用例文件")
        
        logger.info(f"发现{len(case_files)}个用例文件：{[f.name for f in case_files]}")
        return case_files

    def generate_test_methods(self):
        """动态生成pytest测试方法"""
        case_files = self.discover_cases()
        
        for case_file in case_files:
            # 生成唯一测试方法名（模块_目录_文件名）
            rel_path = case_file.relative_to(self.case_root)
            test_name = f"test_{rel_path.parent.name}_{rel_path.stem}".replace("/", "_")
            
            # 定义测试方法
            def test_func(case=case_file):
                self.run_case(case)
            
            # 绑定到测试类
            setattr(AutoTestRunner, test_name, test_func)

    def run_case(self, case_file: Path):
        """执行单个YAML用例文件"""
        case_data = DataLoader.load_yaml(str(case_file))
        # 复用ApiTestBase中的测试逻辑
        self.test_api_normal_use(case_data)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        logger.error("请指定模块名：python run_tests.py [模块名]")
        sys.exit(1)
    
    module_name = sys.argv[1]
    runner = AutoTestRunner(module_name)
    runner.init_config()  # 初始化API客户端等（复用test_base中的逻辑）
    runner.generate_test_methods()
    
    # 执行pytest并生成报告
    pytest.main([
        __file__,  # 当前文件作为测试入口
        "-v",
        "--html=report.html"  # 生成HTML报告
    ])