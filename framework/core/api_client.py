import requests
import json  # 新增：导入json模块
from typing import Dict, Optional, Any
from requests import Response
from utils.common import logger

class ApiClient:
    """接口请求客户端：支持JSON格式URL参数"""
    
    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        logger.info(f"初始化API客户端，基础URL：{self.base_url}")
    
    def set_headers(self, headers: Dict[str, str]) -> None:
        """设置全局请求头"""
        self.session.headers.update(headers)
        logger.info(f"更新全局请求头：{headers}")
    
    def send_request(
        self,
        method: str,
        url_path: str,
        params: Optional[Dict] = None,
        params_json: Optional[str] = None,  # 新增：JSON字符串格式参数
        params_file: Optional[str] = None,  # 新增：JSON文件格式参数
        json_data: Optional[Dict] = None,
        data: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        graphql: Optional[Dict] = None
    ) -> Response:
        """
        发送接口请求（新增JSON格式URL参数支持）
        :param params_json: URL参数（JSON字符串格式，如'{"page":1,"size":10}'）
        :param params_file: URL参数（JSON文件路径，如"params/user_list.json"）
        其他参数不变
        """
        full_url = f"{self.base_url}/{url_path.lstrip('/')}"
        method = method.upper()
        
        # 合并请求头
        request_headers = self.session.headers.copy()
        if headers:
            request_headers.update(headers)
        if graphql and "Content-Type" not in request_headers:
            request_headers["Content-Type"] = "application/json"
        
        # 新增：解析URL参数（优先级：params_file > params_json > params）
        final_params = {}
        if params_file:
            # 加载JSON文件参数
            try:
                with open(params_file, "r", encoding="utf-8") as f:
                    final_params = json.load(f)
                logger.info(f"加载URL参数文件：{params_file} → {final_params}")
            except Exception as e:
                logger.error(f"解析参数文件失败：{params_file} - {str(e)}")
                raise
        elif params_json:
            # 解析JSON字符串参数
            try:
                final_params = json.loads(params_json)
                logger.info(f"解析URL参数JSON字符串：{params_json} → {final_params}")
            except Exception as e:
                logger.error(f"解析参数JSON字符串失败：{params_json} - {str(e)}")
                raise
        elif params:
            # 原有字典格式参数
            final_params = params
        
        # 构建请求体（GraphQL优先）
        request_json = None
        if graphql:
            request_json = {
                "query": graphql.get("query", "").strip(),
                "variables": graphql.get("variables", {})
            }
            if not request_json["query"]:
                raise ValueError("GraphQL请求缺少必填字段：query")
        else:
            request_json = json_data

        # 打印请求日志（更新为final_params）
        logger.info(f"\n【请求】{method} {full_url}")
        logger.info(f"请求头：{request_headers}")
        if final_params:
            logger.info(f"URL参数：{final_params}")
        if data:
            logger.info(f"表单数据：{data}")
        if graphql:
            logger.info(f"GraphQL Query：\n{graphql.get('query')}")
            logger.info(f"GraphQL Variables：{graphql.get('variables')}")
        elif request_json:
            logger.info(f"JSON数据：{request_json}")
        
        try:
            response = self.session.request(
                method=method,
                url=full_url,
                params=final_params,  # 使用解析后的最终参数
                json=request_json,
                data=data,
                headers=request_headers,
                timeout=self.timeout
            )
            
            # 打印响应日志
            logger.info(f"\n【响应】状态码：{response.status_code}")
            try:
                response_json = response.json()
                # 使用json.dumps格式化输出，增加缩进和中文支持
                formatted_response = json.dumps(response_json, ensure_ascii=False, indent=2)
                logger.info(f"响应体：\n{formatted_response}")
                if graphql and "errors" in response_json and response_json["errors"]:
                    logger.error(f"GraphQL执行错误：\n{json.dumps(response_json['errors'], ensure_ascii=False, indent=2)}")
                    raise RuntimeError(f"GraphQL执行错误：{response_json['errors']}")
            except ValueError:
                logger.info(f"响应体：{response.text}")
            
            return response
        except Exception as e:
            logger.error(f"请求失败：{str(e)}")
            raise RuntimeError(f"请求失败：{str(e)}")