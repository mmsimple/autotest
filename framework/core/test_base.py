import pytest
from pathlib import Path
from typing import Dict, Optional, Any, List
from .api_client import ApiClient
from .data_comparator import DataComparator
from utils.data_loader import DataLoader
from utils.db_adapter import DatabaseAdapter
from utils.common import logger
import json
import tempfile
import zipfile
import os
import re
from pathlib import Path
from filecmp import dircmp
import requests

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
        # 优先从config.auth中读取token
        auth_token = cls.config.get("auth", {}).get("token") or cls.auth_info.get("token")
        if auth_token:
            cls.api_client.set_headers({"Authorization": f"Bearer {auth_token}"})
        # 支持账号密码认证（Basic Auth）
        auth_username = cls.config.get("auth", {}).get("username") or cls.auth_info.get("username")
        auth_password = cls.config.get("auth", {}).get("password") or cls.auth_info.get("password")
        if auth_username and auth_password:
            cls.api_client.session.auth = (
                auth_username,
                auth_password
            )
        
        # 5. 初始化数据库（如需）
        db_config = cls.config.get("database")
        if db_config:
            try:
                cls.db_adapter = DatabaseAdapter(db_config)
            except Exception as e:
                logger.error(f"数据库初始化失败：{str(e)}")
                raise
        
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
        array_order_insensitive: bool = False,
        file_download: Optional[Dict] = None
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
        
        # 3. 解析响应体（支持JSON和文本）
        if expected_data:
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

        if file_download and file_download.get("enable"):
            self._handle_file_download(
                response=response,
                download_config=file_download
            )

    def _handle_file_download(self, response: Any, download_config: Dict):
        """处理ZIP下载、解压及与target文件夹对比"""
        try:
            # 1. 解析响应数据（获取filePath等参数）
            response_json = response.json()

            # 2. 构建下载参数（支持从响应提取变量，如${response.data}）
            params = {}
            for key, value in download_config["params"].items():
                if value.startswith("${response."):
                    # 提取响应字段（如${response.data} → data字段）
                    field = value[11:-1]  # 截取"response."后面的内容
                    file_path = self._get_nested_field(response_json, field)
                    if 'minio://mas-ideas-atc' in file_path:
                        file_path = file_path.split('minio://mas-ideas-atc')[1]
                    params[key] = file_path

                else:
                    params[key] = value
            url_path = download_config['url_path'] + '/api/v2/ideas/file_V2/download'
            # 3. 发送下载请求
            download_response = requests.post(
                url=url_path,
                params=params,
                headers=download_config.get("headers", {})
            )
            assert download_response.status_code == 200, "文件下载失败"
        
            # 4. 保存下载的ZIP文件到临时目录
            with tempfile.TemporaryDirectory() as temp_dir:
                zip_save_path = os.path.join(temp_dir, params["fileName"])
                with open(zip_save_path, "wb") as f:
                    f.write(download_response.content)

                print('temp_dir', temp_dir)
                # 5. 解压ZIP到临时目录
                unzip_dir = os.path.join(temp_dir, "unzipped")
                os.makedirs(unzip_dir, exist_ok=True)
                with zipfile.ZipFile(zip_save_path, "r") as zf:
                    zf.extractall(unzip_dir)

                # 6. 与target文件夹对比
                target_folder = download_config["target_folder"]
                # 构建target文件夹的绝对路径（基于测试模块路径）
                actual_target_path = Path(self.module_path) / target_folder
                assert actual_target_path.exists(), f"目标文件夹不存在：{actual_target_path}"

                # 执行对比
                self._compare_folders(
                    actual_dir=unzip_dir,
                    expected_dir=str(actual_target_path),
                    ignore_files=download_config.get("ignore_files", []),
                    ignore_content=download_config.get("ignore_content", [])
                )

        except Exception as e:
            raise RuntimeError(f"文件下载/对比失败：{str(e)}")

    # 新增：提取嵌套字段（支持a.b.c格式）
    def _get_nested_field(self, data: Dict, field_path: str) -> Any:
        current = data
        for field in field_path.split("."):
            current = current.get(field)
            if current is None:
                return None
        return current


     # 新增：对比两个文件夹
    def _compare_folders(self, actual_dir: str, expected_dir: str, ignore_files: List[str], ignore_content: List[str]):
        """对比文件夹结构和文件内容，支持忽略文件和内容"""
        dc = dircmp(actual_dir, expected_dir)

        # 检查差异文件和新增/缺失文件
        diffs = []
        if dc.left_only:
            diffs.append(f"实际目录多了文件：{dc.left_only}")
        if dc.right_only:
            diffs.append(f"目标目录多了文件：{dc.right_only}")
        if dc.diff_files:
            diffs.append(f"文件内容不一致：{dc.diff_files}")

        # 断言是否有差异
        if diffs:
            raise AssertionError("文件夹对比失败：\n" + "\n".join(diffs))

        # 递归对比子目录
        for sub_dc in dc.subdirs.values():
            self._compare_folders(
                actual_dir=sub_dc.left,
                expected_dir=sub_dc.right,
                ignore_files=ignore_files,
                ignore_content=ignore_content
            )

        # 对比文件内容（忽略指定模式）
        for common_file in dc.common_files:
            actual_file = os.path.join(actual_dir, common_file)
            expected_file = os.path.join(expected_dir, common_file)

            # 检查是否需要忽略该文件
            if self._should_ignore_file(common_file, ignore_files):
                continue

            # 读取文件内容并忽略指定行
            actual_content = self._read_file_with_ignore(actual_file, ignore_content)
            expected_content = self._read_file_with_ignore(expected_file, ignore_content)

            assert actual_content == expected_content, f"文件内容不一致：{common_file}"

    # 新增：判断文件是否需要忽略
    def _should_ignore_file(self, filename: str, ignore_patterns: List[str]) -> bool:
        for pattern in ignore_patterns:
            if re.match(pattern.replace("*", ".*"), filename):
                return True
        return False

    # 新增：读取文件并忽略指定内容行
    def _read_file_with_ignore(self, file_path: str, ignore_patterns: List[str]) -> str:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        # 过滤掉需要忽略的行
        filtered_lines = []
        for line in lines:
            if not any(re.search(pattern, line) for pattern in ignore_patterns):
                filtered_lines.append(line)
        return "".join(filtered_lines) 

    def api_normal_use(self, case_data):
        """测试普通API能否正常使用（支持JSON格式参数和SQL操作）"""
        # 1. 加载用例
        request_config = case_data["request"]
        expected_config = case_data["expected"]
        compare_config = case_data.get("compare", {})
        sql_operations = case_data.get("sql_operations", {})
        sql_validation = case_data.get("sql_validation", {})
        csv_import = case_data.get("csv_import", {})
        
        # 2. 执行CSV导入（如果有配置）
        if csv_import and self.db_adapter:
            file_path = csv_import.get("file_path")
            table_name = csv_import.get("table_name")
            if file_path and table_name:
                # 构建完整的CSV文件路径
                full_file_path = Path(self.module_path) / file_path
                logger.info(f"导入CSV数据：{full_file_path} → {table_name}")
                self.db_adapter.import_csv(str(full_file_path), table_name)
        
        # 3. 执行测试前SQL（如果有配置）
        if sql_operations and self.db_adapter:
            pre_sql = sql_operations.get("pre_sql")
            if pre_sql:
                # 检查是否是SQL文件路径
                if pre_sql.endswith(".sql"):
                    # 构建完整的SQL文件路径
                    sql_file_path = Path(self.module_path) / pre_sql
                    logger.info(f"执行测试前SQL文件：{sql_file_path}")
                    self.db_adapter.execute_sql_file(str(sql_file_path))
                else:
                    logger.info(f"执行测试前SQL：{pre_sql}")
                    self.db_adapter.execute_sql(pre_sql)
        
        # 4. 准备GraphQL请求（如果有配置）
        graphql_config = None
        if request_config.get("graphql"):
            graphql_config = request_config.get("graphql")
            # 检查是否是GraphQL文件路径
            if graphql_config.get("query_file"):
                # 构建完整的GraphQL文件路径
                gql_file_path = Path(self.module_path) / graphql_config.get("query_file")
                logger.info(f"读取GraphQL查询文件：{gql_file_path}")
                with open(gql_file_path, "r", encoding="utf-8") as f:
                    graphql_config["query"] = f.read().strip()
        
        # 5. 发送API请求（新增params_json和params_file参数传递，支持GraphQL）
        response = self.api_client.send_request(
            method=request_config["method"],
            url_path=request_config["url_path"],
            params=request_config.get("params"),  # 原有格式
            params_json=request_config.get("params_json"),  # 新增：JSON字符串格式
            params_file=request_config.get("params_file"),  # 新增：JSON文件格式
            json_data=json.loads(request_config.get("json_data")) if request_config.get("json_data") else None,  # POST/PUT的JSON请求体
            data=request_config.get("data"),  # 表单请求体
            headers=request_config.get("headers"),
            graphql=graphql_config  # 新增：GraphQL请求配置
        )

        # 5. 验证接口是否正常使用
        self.assert_api(
            response=response,
            expected_status_code=expected_config["status_code"],
            expected_data=expected_config.get("data"),
            ignore_fields=compare_config.get("ignore_fields", []),
            array_order_insensitive=compare_config.get("array_order_insensitive", False),
            file_download=case_data.get("file_download") 
        )
        
        # 6. 执行SQL验证（如果有配置）
        if sql_validation and self.db_adapter:
            query = sql_validation.get("query")
            validation_rules = sql_validation.get("validation_rules", [])
            expected_file = sql_validation.get("expected_file")
            
            if query and validation_rules:
                logger.info(f"执行SQL验证：{query}")
                result = self.db_adapter.execute_sql(query)
                
                # 验证查询结果
                if result:
                    # 检查是否需要文件验证
                    if expected_file:
                        # 加载预期结果文件
                        expected_file_path = Path(self.module_path) / "test_data" / expected_file
                        if not expected_file_path.exists():
                            raise FileNotFoundError(f"预期结果文件不存在：{expected_file_path}")
                        
                        # 根据文件类型加载数据
                        if expected_file.endswith(".json"):
                            expected_data = DataLoader.load_json(str(expected_file_path))
                        elif expected_file.endswith(".csv"):
                            expected_data = DataLoader.load_csv(str(expected_file_path))
                        else:
                            raise ValueError(f"不支持的文件类型：{expected_file}")
                        
                        logger.info(f"加载预期结果文件：{expected_file_path}")
                        logger.info(f"预期数据：{expected_data}")
                        logger.info(f"实际数据：{result}")
                        
                        # 对比实际结果与预期结果
                        if len(result) != len(expected_data):
                            raise AssertionError(f"数据条数不匹配：实际{len(result)}条，预期{len(expected_data)}条")
                        
                        # 逐条对比数据
                        all_passed = True
                        for i, (actual, expected) in enumerate(zip(result, expected_data)):
                            # 对比每条记录的字段
                            for key, expected_value in expected.items():
                                if key in actual:
                                    actual_value = actual[key]
                                    # 处理可能的类型差异
                                    if isinstance(actual_value, str) and isinstance(expected_value, int):
                                        try:
                                            actual_value = int(actual_value)
                                        except:
                                            pass
                                    elif isinstance(actual_value, int) and isinstance(expected_value, str):
                                        try:
                                            expected_value = int(expected_value)
                                        except:
                                            pass
                                    
                                    if actual_value != expected_value:
                                        logger.error(f"✗ 对比[{i}]：字段 {key} 不匹配：实际={actual_value}，预期={expected_value}")
                                        all_passed = False
                                else:
                                    logger.error(f"✗ 对比[{i}]：字段 {key} 在实际结果中不存在")
                                    all_passed = False
                            
                            if all_passed:
                                logger.info(f"✓ 对比[{i}]：记录匹配")
                        
                        if not all_passed:
                            raise AssertionError("实际结果与预期结果不匹配")
                        
                        logger.info("✓ SQL查询结果与预期文件对比通过")
                    else:
                        # 检查是否需要对比dataList数组
                        dataList_validation = False
                        for rule in validation_rules:
                            if rule.get("field") == "dataList":
                                dataList_validation = True
                                break
                        
                        if dataList_validation:
                            # 解析API响应中的dataList字段
                            try:
                                actual_data = response.json()
                                
                                # 获取验证规则中的配置
                                dataList_config = None
                                for rule in validation_rules:
                                    if rule.get("field") == "dataList":
                                        dataList_config = rule
                                        break
                                
                                if not dataList_config:
                                    raise AssertionError("dataList验证规则配置不完整")
                                
                                # 获取配置参数
                                api_path = dataList_config.get("api_path", "data.oTDDocumentStatusPreviewQuery.queryOne.dataList")
                                api_key_field = dataList_config.get("api_key_field", "status")
                                db_key_field = dataList_config.get("db_key_field", "to_status")
                                
                                # 获取字段映射配置（支持多字段对比）
                                field_mappings = dataList_config.get("field_mappings", [])
                                
                                # 如果没有配置字段映射，使用旧的单字段配置作为默认
                                if not field_mappings:
                                    api_value_field = dataList_config.get("api_value_field", "qty")
                                    db_value_field = dataList_config.get("db_value_field", "qty")
                                    field_mappings = [{
                                        "api_field": api_value_field,
                                        "db_field": db_value_field
                                    }]
                                
                                # 解析API路径获取dataList
                                api_data = actual_data
                                for path_part in api_path.split("."):
                                    if isinstance(api_data, dict):
                                        api_data = api_data.get(path_part)
                                    else:
                                        api_data = None
                                        break
                                
                                dataList_str = api_data
                                
                                if dataList_str:
                                    # 检查dataList_str是否已经是列表
                                    if isinstance(dataList_str, list):
                                        api_dataList = dataList_str
                                    else:
                                        api_dataList = json.loads(dataList_str)
                                    logger.info(f"解析API dataList：共{len(api_dataList)}个元素")
                                    logger.info(f"数据库查询结果：共{len(result)}条记录")
                                    logger.info(f"对比配置：API(key={api_key_field}), DB(key={db_key_field}), 字段映射={field_mappings}")
                                    
                                    # 创建API数据列表（支持相同key的多条记录，支持多字段）
                                    api_list = []
                                    for item in api_dataList:
                                        key = item.get(api_key_field)
                                        if key is not None:
                                            api_record = {"key": key, "fields": {}}
                                            for mapping in field_mappings:
                                                api_field = mapping.get("api_field")
                                                if api_field:
                                                    value = item.get(api_field)
                                                    if value is not None:
                                                        try:
                                                            api_record["fields"][api_field] = int(value)
                                                        except (ValueError, TypeError):
                                                            api_record["fields"][api_field] = value
                                            if api_record["fields"]:
                                                api_list.append(api_record)
                                    logger.info(f"API数据列表：{api_list}")
                                    
                                    # 创建数据库数据列表（支持相同key的多条记录，支持多字段）
                                    db_list = []
                                    for item in result:
                                        key = item.get(db_key_field)
                                        if key is not None:
                                            db_record = {"key": key, "fields": {}}
                                            for mapping in field_mappings:
                                                db_field = mapping.get("db_field")
                                                if db_field:
                                                    value = item.get(db_field)
                                                    if value is not None:
                                                        db_record["fields"][db_field] = value
                                            if db_record["fields"]:
                                                db_list.append(db_record)
                                    logger.info(f"数据库数据列表：{db_list}")
                                    
                                    # 对比数据（挨个对比，支持多字段）
                                    all_passed = True
                                    
                                    # 检查API中的每条记录是否在数据库中存在
                                    for i, api_item in enumerate(api_list):
                                        api_key = api_item["key"]
                                        api_fields = api_item["fields"]
                                        
                                        # 在数据库中查找匹配的记录
                                        matched = False
                                        for j, db_item in enumerate(db_list):
                                            db_key = db_item["key"]
                                            db_fields = db_item["fields"]
                                            
                                            # 首先检查key是否匹配
                                            if api_key == db_key:
                                                # 然后检查所有字段是否匹配
                                                fields_matched = True
                                                for mapping in field_mappings:
                                                    api_field = mapping.get("api_field")
                                                    db_field = mapping.get("db_field")
                                                    
                                                    if api_field and db_field:
                                                        api_value = api_fields.get(api_field)
                                                        db_value = db_fields.get(db_field)
                                                        
                                                        if api_value != db_value:
                                                            logger.error(f"✗ 对比[{i}]：key={api_key}, 字段{api_field}不匹配：API={api_value}, DB={db_value}")
                                                            fields_matched = False
                                                            break
                                                
                                                if fields_matched:
                                                    logger.info(f"✓ 对比[{i}]：key={api_key} 所有字段匹配数据库记录[{j}]")
                                                    matched = True
                                                    break
                                        
                                        if not matched:
                                            logger.error(f"✗ 对比[{i}]：key={api_key} 在数据库中未找到匹配记录")
                                            all_passed = False
                                    
                                    # 检查数据库中的每条记录是否在API中存在
                                    for i, db_item in enumerate(db_list):
                                        db_key = db_item["key"]
                                        db_fields = db_item["fields"]
                                        
                                        # 在API中查找匹配的记录
                                        matched = False
                                        for j, api_item in enumerate(api_list):
                                            api_key = api_item["key"]
                                            api_fields = api_item["fields"]
                                            
                                            # 首先检查key是否匹配
                                            if db_key == api_key:
                                                # 然后检查所有字段是否匹配
                                                fields_matched = True
                                                for mapping in field_mappings:
                                                    api_field = mapping.get("api_field")
                                                    db_field = mapping.get("db_field")
                                                    
                                                    if api_field and db_field:
                                                        api_value = api_fields.get(api_field)
                                                        db_value = db_fields.get(db_field)
                                                        
                                                        if api_value != db_value:
                                                            fields_matched = False
                                                            break
                                                
                                                if fields_matched:
                                                    matched = True
                                                    break
                                        
                                        if not matched:
                                            logger.error(f"✗ 数据库记录[{i}]：key={db_key} 在API中未找到匹配记录")
                                            all_passed = False
                                    
                                    if not all_passed:
                                        raise AssertionError("dataList与数据库数据对比失败")
                                    
                                    logger.info("✓ dataList与数据库数据对比通过")
                                else:
                                    logger.error(f"API响应中未找到dataList字段：{api_path}")
                                    raise AssertionError(f"API响应中未找到dataList字段：{api_path}")
                            except Exception as e:
                                logger.error(f"解析dataList失败：{str(e)}")
                                raise RuntimeError(f"解析dataList失败：{str(e)}")
                        else:
                            # 原有逻辑：验证单个字段
                            for rule in validation_rules:
                                field = rule.get("field")
                                operator = rule.get("operator", "equals")
                                expected = rule.get("expected")
                                
                                if field in result[0]:
                                    actual = result[0][field]
                                    if operator == "equals":
                                        assert actual == expected, f"字段 {field} 验证失败：实际值 {actual}，期望值 {expected}"
                                    elif operator == "contains":
                                        assert expected in actual, f"字段 {field} 验证失败：实际值 {actual} 不包含期望值 {expected}"
                                    elif operator == "greater_than":
                                        assert actual > expected, f"字段 {field} 验证失败：实际值 {actual} 不大于期望值 {expected}"
                                    elif operator == "less_than":
                                        assert actual < expected, f"字段 {field} 验证失败：实际值 {actual} 不小于期望值 {expected}"
                                    logger.info(f"✓ 字段 {field} 验证通过：{actual} {operator} {expected}")
                else:
                    logger.error("SQL验证查询未返回结果")
                    raise AssertionError("SQL验证查询未返回结果")
        
        # 7. 执行测试后SQL（如果有配置）
        if sql_operations and self.db_adapter:
            post_sql = sql_operations.get("post_sql")
            if post_sql:
                # 检查是否是SQL文件路径
                if post_sql.endswith(".sql"):
                    # 构建完整的SQL文件路径
                    sql_file_path = Path(self.module_path) / post_sql
                    logger.info(f"执行测试后SQL文件：{sql_file_path}")
                    self.db_adapter.execute_sql_file(str(sql_file_path))
                else:
                    logger.info(f"执行测试后SQL：{post_sql}")
                    self.db_adapter.execute_sql(post_sql)