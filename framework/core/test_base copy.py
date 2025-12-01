import sys
import json
import yaml
from pathlib import Path
from core.api_client import ApiClient
from utils.common import logger
from utils.data_loader import DataLoader
from core.data_comparator import DataComparator
from typing import Dict, Optional, Any, List

class ApiTestBase:
    module_path: str = ""  # 由子类指定（如 "tests/aps_backend"）
    function_dir: str = ""  # 用例目录
    config: Dict[str, Any] = {}  # 存储模块级公共配置

    def setup_class(self):
        """类初始化：加载模块级 config.yaml + 登录获取 token"""
        self.load_module_config()  # 加载公共配置
        self.api_client = ApiClient(base_url=self.config["api"]["base_url"])  # 传入 baseurl
        self.login_and_set_token()  # 自动登录，设置 token 到请求头

    def load_module_config(self):
        """加载模块下的 config.yaml 公共配置"""
        config_path = Path(self.module_path) / "config.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"模块配置文件不存在：{config_path.resolve()}")
        
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        logger.info(f"加载模块配置成功：{self.config}")

    def login_and_set_token(self):
        """自动登录，获取 token 并添加到公共请求头（可选，根据需要启用）"""
        login_config = self.config.get("login")
        if not login_config:
            logger.warning("未配置登录信息，跳过自动登录")
            return
        
        # 发送登录请求
        response = self.api_client.send_request(
            method=login_config["method"],
            url_path=login_config["url_path"],
            json={
                "username": login_config["username"],
                "password": login_config["password"]
            }
        )
        
        # 提取 token（根据 login.token_key 路径提取，如 "data.token"）
        token_key = login_config["token_key"]
        token = DataLoader.get_value_from_dict(response.json(), token_key)  # 需实现字典深层取值工具
        if token:
            # 将 token 添加到公共请求头（如 Bearer Token）
            self.config["headers"]["Authorization"] = f"Bearer {token}"
            logger.info("自动登录成功，已添加 token 到请求头")
        else:
            raise ValueError("登录失败：未从响应中提取到 token")

    def scan_all_case_files(self):
        """扫描所有 function_dir 目录下的 YAML 用例文件（核心：多目录支持）"""
        case_files = []
        module_path_obj = Path(self.module_path)
        
        # 遍历每个用例目录
        for dir_name in self.function_dir:
            dir_path = module_path_obj / dir_name
            if not dir_path.exists():
                logger.warning(f"用例目录不存在，跳过：{dir_path.resolve()}")
                continue
            
            # 收集该目录下所有 .yaml 文件
            yaml_files = list(dir_path.glob("*.yaml"))
            case_files.extend(yaml_files)
            logger.info(f"从 {dir_name} 目录加载到 {len(yaml_files)} 个用例文件")
        
        if not case_files:
            raise FileNotFoundError("未在任何用例目录中找到 YAML 用例文件")
        
        return case_files

    def load_multi_case(self, case_file_path):
        """加载多场景 YAML 用例文件（适配多目录：接收完整路径）"""
        # 直接使用传入的完整文件路径，无需拼接（避免多目录路径错误）
        with open(case_file_path, "r", encoding="utf-8") as f:
            case_data = yaml.safe_load(f)
        
        cases = case_data.get("cases", [])
        if not cases:
            raise ValueError(f"用例文件 {case_file_path.name} 中未找到 cases 节点")
        
        logger.info(f"从 {case_file_path.name} 加载到 {len(cases)} 个用例场景")
        return cases


    def run_single_scenario(self, scenario):
        """执行单个用例场景（复用请求+断言逻辑）"""
        scenario_name = scenario["name"]
        logger.info(f"开始执行用例：{scenario_name}")
        
        # 合并配置：用例场景配置覆盖公共配置
        request_config = scenario["request"]
        expected = scenario["expected"]
        
        # 合并请求头（公共 headers + 用例 headers）
        common_headers = self.config["headers"].copy()
        case_headers = request_config.get("headers", {})
        final_headers = {**common_headers, **case_headers}  # 用例 headers 覆盖公共 headers
        
        # 处理 json_data 字符串转 dict
        json_data_str = request_config.get("json_data", "")
        request_json = json.loads(json_data_str) if json_data_str else {}
        
        # 发送请求（baseurl 已在 api_client 中配置，只需传 url_path）
        response = self.api_client.send_request(
            method=request_config.get("method", "POST"),
            url_path=request_config["url_path"],
            params=request_config.get("params"),  # 原有格式
            params_json=request_config.get("params_json"),  # 新增：JSON字符串格式
            params_file=request_config.get("params_file"),
            json=request_json,
            params=request_config.get("url_params", {}),
            headers=final_headers,
            data=request_config.get("data"),
            timeout=self.config["api"]["timeout"]
        )
        
        # 断言响应结果
        try:
            self.assert_api(
                response=response,
                expected_status_code=expected["status_code"],
                expected_data=expected["data"]
            )
            logger.info(f"用例 {scenario_name} 执行成功✅")
        except AssertionError as e:
            logger.error(f"用例 {scenario_name} 执行失败❌：{str(e)}")
            raise  # 抛出异常，让 pytest 标记失败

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