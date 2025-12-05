import pytest
from pathlib import Path
from typing import Dict, Optional, Any, List
from .api_client import ApiClient
from .data_comparator import DataComparator
from utils.data_loader import DataLoader
from utils.db_adapter import DatabaseAdapter
from utils.common import logger
import json



class ApiTestBase:
    """API测试基类：所有测试用例继承此类"""
    # 子类必须指定的参数
    module_path: str = ""  # 模块路径（如"tests/module1"）
    function_dir: str = ""  # 功能用例目录（如"function_test"）
    
    # 框架自动初始化的对象
    config: Dict[str, Any] = {}
    auth_info: Dict[str, Any] = {}
    api_client: ApiClient = None
    db_adapter: Optional[DatabaseAdapter] = None
    extracted_vars: Dict[str, Any] = {}
    
    @classmethod
    def setup_class(cls):
        

        """类级别前置：初始化配置、客户端、数据库"""
        # 1. 加载模块配置（config.yaml）
        config_path = Path(cls.module_path) / "config.yaml"
        print('config_path', config_path)
        cls.config = DataLoader.load_yaml(str(config_path))
        
        # # 2. 加载认证配置（common/test_auth.yaml）
        # auth_path = Path(cls.module_path) / "common" / "test_auth.yaml"
        # cls.auth_info = DataLoader.load_yaml(str(auth_path))
        
        # 3. 初始化API客户端
        api_config = cls.config.get("api", {})
        base_url = api_config.get("base_url")
        if not base_url:   
            raise ValueError("配置文件中未指定api.base_url")
        cls.api_client = ApiClient(
            base_url=base_url,
            timeout=api_config.get("timeout", 10)
        )
        
        # 4. 设置认证头（默认Bearer Token，可自定义）
        auth_token = cls.auth_info.get("token")
        if auth_token:
            cls.api_client.set_headers({"Authorization": f"Bearer {auth_token}"})
        # 支持账号密码认证（Basic Auth）
        if cls.auth_info.get("username") and cls.auth_info.get("password"):
            cls.api_client.session.auth = (
                cls.auth_info["username"],
                cls.auth_info["password"]
            )
        
        # 5. 初始化数据库（如需）
        db_config = cls.config.get("database")
        if db_config:
            cls.db_adapter = DatabaseAdapter(db_config)
        
        logger.info(f"===== {cls.__name__} 测试类初始化完成 =====")
    
    def init_config(self):
        """初始化配置（确保优先执行）"""
        # 若未加载配置，则强制加载
        if not self.config:
            self.load_module_config()  # 显式调用配置加载
        # 初始化API客户端（依赖config）
        self._init_api_client()

    def load_module_config(self):
        """加载模块的config.yaml（独立方法，确保可被调用）"""
        if not self.module_path:
            raise ValueError("请在子类中设置 module_path（模块路径）")
        
        config_path = Path(self.module_path) / "config.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在：{config_path}")
        
        self.config = DataLoader.load_yaml(str(config_path))
        logger.info(f"成功加载配置：{self.config}")

    @classmethod
    def _init_api_client(cls):
        """基于config初始化API客户端"""
        api_config = cls.config.get("api") # 注意改为 cls.config
        if not api_config or not api_config.get("base_url"):
            raise KeyError("config.yaml中缺少api.base_url配置")
        
        cls.api_client = ApiClient(
            base_url=api_config["base_url"],
            timeout=api_config.get("timeout", 15)
        )


    def setup_method(self):
        """方法级别前置：执行SQL初始化数据"""
        if not self.db_adapter:
            return
        
        init_sql_path = Path(self.module_path) / "test_data" / "sql" / "init_user.sql"
        if init_sql_path.exists():
            logger.info(f"\n执行前置初始化SQL：{init_sql_path}")
            self.db_adapter.execute_sql_file(str(init_sql_path))
    
    def teardown_method(self):
        """方法级别后置：执行SQL清理数据"""
        if not self.db_adapter:
            return
        
        clean_sql_path = Path(self.module_path) / "test_data" / "sql" / "clean_user.sql"
        if clean_sql_path.exists():
            logger.info(f"\n执行后置清理SQL：{clean_sql_path}")
            self.db_adapter.execute_sql_file(str(clean_sql_path))
    
    def load_case(self, case_file: str) -> Dict[str, Any]:
        """加载用例配置（YAML文件）"""
        case_path = Path(self.module_path) / self.function_dir / case_file
        return DataLoader.load_yaml(str(case_path))
    
    def load_csv(self, csv_file: str = "test_users.csv") -> List[Dict[str, str]]:
        """加载CSV测试数据"""
        csv_path = Path(self.module_path) / "test_data" / "csv" / csv_file
        return DataLoader.load_csv(str(csv_path))
    
    def assert_api(
        self,
        response: Any,
        expected_status_code: int = 200,
        expected_data: Optional[Dict] = None,
        ignore_fields: Optional[List[str]] = None,
        array_order_insensitive: bool = False
    ):
        """
        接口响应断言：状态码 + 响应数据对比
        :param response: ApiClient返回的Response对象
        :param expected_status_code: 期望状态码
        :param expected_data: 期望响应体
        :param ignore_fields: 忽略的字段
        :param array_order_insensitive: 数组忽略顺序
        """
        # 1. 状态码断言
        assert response.status_code == expected_status_code, \
            f"状态码不匹配：实际{response.status_code}，期望{expected_status_code}"
        
        # 2. 响应体断言（如未指定则跳过）
        if not expected_data:
            logger.info("未指定期望响应体，跳过数据对比")
            return
        
        # 3. 解析响应体（支持JSON和文本）
        try:
            actual_data = response.json()
        except:
            actual_data = response.text
            logger.warning("响应体不是JSON格式，进行文本对比")
        
        # 4. 数据对比
        DataComparator.compare(
            actual=actual_data,
            expected=expected_data,
            ignore_fields=ignore_fields,
            array_order_insensitive=array_order_insensitive
        )

        # tests/test_module1_api.py（修改测试脚本中的请求逻辑）
    def api_normal_use(self, case_data):
        """测试普通API能否正常使用（支持JSON格式参数）"""
        # 1. 加载用例
        request_config = case_data["request"]
        expected_config = case_data["expected"]
        compare_config = case_data.get("compare", {})
        
        # 2. 发送API请求（新增params_json和params_file参数传递）
        response = self.api_client.send_request(
            method=request_config["method"],
            url_path=request_config["url_path"],
            params=request_config.get("params"),  # 原有格式
            params_json=request_config.get("params_json"),  # 新增：JSON字符串格式
            params_file=request_config.get("params_file"),  # 新增：JSON文件格式
            json_data=json.loads(request_config.get("json_data")),  # POST/PUT的JSON请求体
            data=request_config.get("data"),  # 表单请求体
            headers=request_config.get("headers")
        )

        expected_config
        
        # 3. 验证接口是否正常使用
        self.assert_api(
            response=response,
            expected_status_code=expected_config["status_code"],
            expected_data=expected_config.get("data"),
            ignore_fields=compare_config.get("ignore_fields", []),
            array_order_insensitive=compare_config.get("array_order_insensitive", False)
        )