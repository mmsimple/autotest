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

    case_files: List[Path] = []  # 关键：定义类属性


    def __init__(self, module_name: str):
        self.module_name = module_name
        # 从环境变量或配置获取外部用例根目录（复用之前的路径管理）
        self.case_root = get_abs_path(DataLoader.get_env("TEST_CASES_ROOT", "tests"))

        print(f"用例根目录：{self.case_root}")

        # 模块对应的用例目录（外部目录结构：test_cases/[module_name]/）
        self.module_path = str(Path(self.case_root) / module_name)
        # 默认用例子目录（可从配置读取）
        self.function_dir = ["function_test", "scene_test", "exception_test"]
        self.case_files: List[Path] = []  # 存储发现的用例文件
        super().__init__()

    def _load_module_config(self):
        """加载模块的config.yaml配置（必须优先执行）"""
        config_path = Path(self.module_path) / "config.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"模块配置文件不存在：{config_path}，请检查模块目录")
        
        # 加载配置并保存到实例属性
        self.config = DataLoader.load_yaml(str(config_path))
        logger.info(f"成功加载模块{self.module_name}的配置：{config_path}")
        self._init_api_client()



    def discover_cases(self) -> List[Path]:
        """发现模块下所有YAML用例文件"""
        module_path = Path(self.module_path)
        if not module_path.exists():
            raise FileNotFoundError(f"模块用例目录不存在：{module_path}")
        
        case_files = []
        for dir_name in self.function_dir:
            case_dir = module_path / dir_name
            # 增加目录存在性检查的日志
            if case_dir.exists():
                logger.info(f"正在查找用例的目录：{case_dir}")
                found = list(case_dir.glob("*.yaml"))
                logger.info(f"在 {dir_name} 目录下找到 {len(found)} 个用例文件")
                case_files.extend(found)
            else:
                logger.warning(f"用例目录不存在：{case_dir}")
        
        if not case_files:
            raise ValueError(f"模块{self.module_name}下未找到YAML用例文件，请检查目录：{module_path}")
        
        self.case_files = sorted(list(set(case_files)))
        logger.info(f"发现{len(case_files)}个用例文件：{[f.name for f in case_files]}")
        return self.case_files

    @pytest.mark.parametrize("case_file", case_files)
    def test_run_case(self, case_file: Path):
        """执行单个用例文件（pytest 可识别的测试方法）"""
        logger.info(f"\n===== 执行用例：{case_file.name} =====")
        case_data = DataLoader.load_yaml(str(case_file))
        self.test_api_normal_use(case_data)  # 复用基类的执行逻辑

    def run_case(self, case_file: Path):
        """执行单个用例（确保用例数据正确加载）"""
        try:
            case_data = DataLoader.load_yaml(str(case_file))
            logger.info(f"\n===== 执行用例：{case_file.name} =====")
            # 验证用例格式合法性
            if "request" not in case_data or "expected" not in case_data:
                raise ValueError(f"用例格式错误，缺少request/expected字段：{case_file}")
            # 调用基类方法执行测试
            self.test_api_normal_use(case_data)
        except Exception as e:
            logger.error(f"用例执行失败：{str(e)}")
            raise  # 抛出异常让pytest捕获为失败


    @pytest.mark.parametrize("case_file", case_files)  # 参数化用例文件列表
    def test_run_case(self, case_file: Path):
        """执行单个用例文件（固定方法名，pytest可识别）"""
        logger.info(f"\n===== 执行用例：{case_file.name} =====")
        # 加载用例数据并执行（复用test_base中的核心逻辑）
        case_data = DataLoader.load_yaml(str(case_file))
        self.test_api_normal_use(case_data)

# 测试执行入口
def run_tests(module_name: str):
    runner = AutoTestRunner(module_name)
    runner._load_module_config()  # 确保配置先加载

    AutoTestRunner.case_files = runner.discover_cases()

    # runner.generate_test_methods()  # 动态生成测试方法
    # 执行pytest测试
    pytest.main([
        __file__,
        "-v", "-s",
        f"--html=report_{module_name}.html"
    ])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法：python run_tests.py <模块名>")
        sys.exit(1)
    module_name = sys.argv[1]
    sys.argv = [sys.argv[0], __file__, "-v", "--html=report.html"]
    pytest.main(sys.argv)