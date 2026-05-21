import yaml
import csv
import json
from pathlib import Path
from typing import Dict, List, Any
from .common import logger
import os


class DataLoader:
    """YAML/CSV数据加载工具"""
    
    # 新增：读取环境变量的方法
    @staticmethod
    def get_env(env_name: str, default: Any = None) -> Any:
        """
        读取环境变量
        :param env_name: 环境变量名
        :param default: 默认值（当环境变量不存在时使用）
        :return: 环境变量值或默认值
        """
        return os.getenv(env_name, default)


    @staticmethod
    def load_yaml(file_path: str) -> Dict[str, Any]:
        """加载YAML文件（支持相对路径/绝对路径）"""
        file_path = Path(file_path)
        if not file_path.exists():
            logger.error(f"YAML文件不存在：{file_path}")
            raise FileNotFoundError(f"YAML文件不存在：{file_path}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                print('case_data', data)
            logger.info(f"成功加载YAML文件：{file_path}")
            return data or {}
        except Exception as e:
            logger.error(f"加载YAML文件失败：{file_path} - {str(e)}")
            raise RuntimeError(f"加载YAML文件失败：{str(e)}")
    
    @staticmethod
    def load_csv(file_path: str) -> List[Dict[str, str]]:
        """加载CSV文件（返回字典列表，第一行为表头）"""
        file_path = Path(file_path)
        if not file_path.exists():
            logger.error(f"CSV文件不存在：{file_path}")
            raise FileNotFoundError(f"CSV文件不存在：{file_path}")
        
        try:
            with open(file_path, "r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                data = list(reader)
            logger.info(f"成功加载CSV文件：{file_path}，共{len(data)}行数据")
            return data
        except Exception as e:
            logger.error(f"加载CSV文件失败：{file_path} - {str(e)}")
            raise RuntimeError(f"加载CSV文件失败：{str(e)}")
    
    @staticmethod
    def save_csv(data: List[Dict[str, Any]], file_path: str, encoding: str = "utf-8") -> None:
        """保存数据到CSV文件"""
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if not data:
            logger.warning("保存CSV数据为空")
            return
        
        try:
            with open(file_path, "w", encoding=encoding, newline="") as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
            logger.info(f"成功保存CSV文件：{file_path}")
        except Exception as e:
            logger.error(f"保存CSV文件失败：{file_path} - {str(e)}")
            raise RuntimeError(f"保存CSV文件失败：{str(e)}")
    
    @staticmethod
    def load_json(file_path: str) -> Any:
        """加载JSON文件"""
        file_path = Path(file_path)
        if not file_path.exists():
            logger.error(f"JSON文件不存在：{file_path}")
            raise FileNotFoundError(f"JSON文件不存在：{file_path}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            logger.info(f"成功加载JSON文件：{file_path}")
            return data
        except Exception as e:
            logger.error(f"加载JSON文件失败：{file_path} - {str(e)}")
            raise RuntimeError(f"加载JSON文件失败：{str(e)}")