import requests
from typing import Dict, Optional, Any
from requests import Response
from ..utils.common import logger

class ApiClient:
    """接口请求客户端：支持GET/POST/PUT/DELETE，自动处理JSON"""
    
    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        logger.info(f"初始化API客户端，基础URL：{self.base_url}")
    
    def set_headers(self, headers: Dict[str, str]) -> None:
        """设置全局请求头（如认证、Content-Type）"""
        self.session.headers.update(headers)
        logger.info(f"更新全局请求头：{headers}")
    
    def send_request(
        self,
        method: str,
        url_path: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        data: Optional[Dict] = None,
        headers: Optional[Dict] = None
    ) -> Response:
        """
        发送接口请求
        :param method: 请求方法（GET/POST/PUT/DELETE）
        :param url_path: 接口路径（如"/users"）
        :param params: URL参数
        :param json_data: JSON请求体
        :param data: 表单请求体
        :param headers: 临时请求头（覆盖全局）
        :return: Response对象
        """
        full_url = f"{self.base_url}/{url_path.lstrip('/')}"
        method = method.upper()
        
        # 合并请求头
        request_headers = self.session.headers.copy()
        if headers:
            request_headers.update(headers)
        
        # 打印请求日志
        logger.info(f"\n【请求】{method} {full_url}")
        logger.info(f"请求头：{request_headers}")
        if params:
            logger.info(f"URL参数：{params}")
        if data:
            logger.info(f"表单数据：{data}")
        if json_data:
            logger.info(f"JSON数据：{json_data}")
        
        try:
            response = self.session.request(
                method=method,
                url=full_url,
                params=params,
                json=json_data,
                data=data,
                headers=request_headers,
                timeout=self.timeout
            )
            
            # 打印响应日志
            logger.info(f"\n【响应】状态码：{response.status_code}")
            try:
                logger.info(f"响应体：{response.json()}")
            except:
                logger.info(f"响应体：{response.text}")
            
            return response
        except Exception as e:
            logger.error(f"请求失败：{str(e)}")
            raise RuntimeError(f"请求失败：{str(e)}")