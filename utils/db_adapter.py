from typing import Dict, List, Any
from pathlib import Path
from dbutils.pooled_db import PooledDB
from .common import logger

# 动态导入数据库驱动
try:
    import pymysql
    from pymysql.cursors import DictCursor as MySqlDictCursor
except ImportError:
    logger.error("未安装MySQL驱动，请执行：pip install pymysql")
    raise

try:
    import psycopg2
    from psycopg2.extras import DictCursor as PgDictCursor
except ImportError:
    logger.error("未安装PostgreSQL驱动，请执行：pip install psycopg2-binary")
    raise

class DatabaseAdapter:
    """MySQL/PostgreSQL统一数据库适配器"""
    SUPPORTED_DB_TYPES = ["mysql", "postgresql"]
    
    def __init__(self, db_config: Dict[str, str]):
        """
        初始化配置示例：
        db_config = {
            "type": "mysql",  # 或 "postgresql"
            "host": "127.0.0.1",
            "port": 3306,  # PG默认5432
            "user": "test",
            "password": "test123",
            "db_name": "test_db",
            "charset": "utf8mb4"  # PG无需指定
        }
        """
        self.db_type = db_config.get("type", "").lower()
        if self.db_type not in self.SUPPORTED_DB_TYPES:
            raise ValueError(f"不支持的数据库类型：{self.db_type}，仅支持{self.SUPPORTED_DB_TYPES}")
        
        self.db_config = db_config
        self.connection_pool = self._init_pool()
        logger.info(f"成功初始化{self.db_type}数据库连接池")
    
    def _init_pool(self) -> PooledDB:
        """初始化数据库连接池"""
        if self.db_type == "mysql":
            return PooledDB(
                creator=pymysql,
                host=self.db_config["host"],
                port=int(self.db_config["port"]),
                user=self.db_config["user"],
                password=self.db_config["password"],
                database=self.db_config["db_name"],
                charset=self.db_config.get("charset", "utf8mb4"),
                cursorclass=MySqlDictCursor,
                maxconnections=10,
                blocking=True
            )
        elif self.db_type == "postgresql":
            return PooledDB(
                creator=psycopg2,
                host=self.db_config["host"],
                port=int(self.db_config["port"]),
                user=self.db_config["user"],
                password=self.db_config["password"],
                dbname=self.db_config["db_name"],
                cursorclass=PgDictCursor,
                maxconnections=10,
                blocking=True
            )
    
    def execute_sql(self, sql: str) -> List[Dict[str, Any]]:
        """执行单条SQL语句"""
        conn = None
        cursor = None
        try:
            conn = self.connection_pool.connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            logger.info(f"执行SQL：{sql}")
            
            if sql.strip().upper().startswith(("SELECT", "SHOW", "DESCRIBE")):
                results = cursor.fetchall()
                logger.info(f"查询结果：{len(results)}条数据")
                return results
            else:
                conn.commit()
                affected = cursor.rowcount
                logger.info(f"SQL执行成功，影响行数：{affected}")
                return [{"affected_rows": affected}]
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"SQL执行失败：{str(e)} - SQL: {sql}")
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
    
    def execute_sql_file(self, sql_path: str) -> List[Dict[str, Any]]:
        """执行SQL文件（支持多行SQL，;分隔）"""
        sql_path = Path(sql_path)
        if not sql_path.exists():
            raise FileNotFoundError(f"SQL文件不存在：{sql_path}")
        
        # 读取并清理SQL（移除注释、空行）
        with open(sql_path, "r", encoding="utf-8") as f:
            sql_content = self._clean_sql(f.read())
            sqls = [s.strip() for s in sql_content.split(";") if s.strip()]
        
        logger.info(f"加载SQL文件：{sql_path}，共{len(sqls)}条SQL")
        results = []
        for sql in sqls:
            results.extend(self.execute_sql(sql))
        return results
    
    def import_csv(self, csv_path: str, table_name: str) -> int:
        """将CSV数据导入数据库表"""
        from .data_loader import DataLoader
        csv_data = DataLoader.load_csv(csv_path)
        if not csv_data:
            raise ValueError(f"CSV文件无数据：{csv_path}")
        
        fields = list(csv_data[0].keys())
        placeholders = "%s" if self.db_type == "mysql" else "%s"
        sql = f"INSERT INTO {table_name} ({','.join(fields)}) VALUES ({','.join([placeholders]*len(fields))})"
        
        conn = None
        cursor = None
        try:
            conn = self.connection_pool.connection()
            cursor = conn.cursor()
            values = [tuple(row[field] for field in fields) for row in csv_data]
            cursor.executemany(sql, values)
            conn.commit()
            logger.info(f"CSV导入成功：{csv_path} → {table_name}，共{len(values)}行")
            return len(values)
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"CSV导入失败：{str(e)}")
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
    
    @staticmethod
    def _clean_sql(sql: str) -> str:
        """清理SQL注释和空行"""
        lines = []
        for line in sql.splitlines():
            line = line.strip()
            if line.startswith(("--", "#")):
                continue
            if "/*" in line and "*/" in line:
                line = line.split("/*")[0] + line.split("*/")[-1]
            if line:
                lines.append(line)
        return " ".join(lines)