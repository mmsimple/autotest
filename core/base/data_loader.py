import yaml
import csv
import pymysql
from pathlib import Path
from typing import Dict, List, Any

class DataLoader:
    """数据加载工具类：支持YAML/CSV/SQL数据读取"""
    
    @staticmethod
    def load_yaml(file_path: str) -> Dict[str, Any]:
        """加载YAML文件"""
        file = Path(file_path)
        if not file.exists():
            raise FileNotFoundError(f"YAML文件不存在：{file_path}")
        with open(file, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    
    @staticmethod
    def load_csv(file_path: str) -> List[Dict[str, str]]:
        """加载CSV文件（返回字典列表，第一行为表头）"""
        file = Path(file_path)
        if not file.exists():
            raise FileNotFoundError(f"CSV文件不存在：{file_path}")
        with open(file, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            return list(reader)
    
    @staticmethod
    def execute_sql(
        sql_path: str, 
        db_config: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """执行SQL文件（支持查询/执行，返回结果列表）"""
        file = Path(sql_path)
        if not file.exists():
            raise FileNotFoundError(f"SQL文件不存在：{sql_path}")
        
        # 读取SQL内容（支持多行SQL，用;分隔）
        with open(file, "r", encoding="utf-8") as f:
            sql_content = f.read().strip().split(";")
            sqls = [sql.strip() for sql in sql_content if sql.strip()]
        
        # 数据库连接
        conn = pymysql.connect(
            host=db_config["host"],
            port=int(db_config["port"]),
            user=db_config["user"],
            password=db_config["password"],
            database=db_config["db_name"],
            charset="utf8mb4"
        )
        cursor = conn.cursor(pymysql.cursors.DictCursor)  # 返回字典格式结果
        results = []
        
        try:
            for sql in sqls:
                cursor.execute(sql)
                # 查询语句返回结果，执行语句返回影响行数
                if sql.strip().upper().startswith(("SELECT", "SHOW", "DESCRIBE")):
                    results.extend(cursor.fetchall())
                else:
                    results.append({"affected_rows": cursor.rowcount})
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"SQL执行失败：{str(e)}")
        finally:
            cursor.close()
            conn.close()
        
        return results