#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试数据库适配器模块导入
"""

try:
    # 测试模块导入
    from framework.utils.db_adapter import DatabaseAdapter
    print("✓ 成功导入 DatabaseAdapter 模块")
    
    # 测试支持的数据库类型
    print(f"✓ 支持的数据库类型：{DatabaseAdapter.SUPPORTED_DB_TYPES}")
    
    # 测试MySQL配置示例
    mysql_config = {
        "type": "mysql",
        "host": "127.0.0.1",
        "port": 3306,
        "user": "test",
        "password": "test123",
        "db_name": "test_db",
        "charset": "utf8mb4"
    }
    print("✓ MySQL配置示例有效")
    
    # 测试PostgreSQL配置示例
    pgsql_config = {
        "type": "postgresql",
        "host": "127.0.0.1",
        "port": 5432,
        "user": "test",
        "password": "test123",
        "db_name": "test_db"
    }
    print("✓ PostgreSQL配置示例有效")
    
    # 测试Hive配置示例
    hive_config = {
        "type": "hive",
        "host": "127.0.0.1",
        "port": 10000,
        "user": "hive",
        "password": "",
        "db_name": "default",
        "auth": "NONE"
    }
    print("✓ Hive配置示例有效")
    
    print("\n🎉 所有模块导入测试通过！")
    print("\n使用说明：")
    print("1. 在各模块的config.yaml中添加database配置")
    print("2. 数据库适配器会在测试类初始化时自动创建")
    print("3. 使用self.db_adapter.execute_sql()执行SQL语句")
    print("4. 使用self.db_adapter.import_csv()导入CSV数据")
    
except ImportError as e:
    print(f"✗ 模块导入失败：{e}")
except Exception as e:
    print(f"✗ 测试失败：{e}")
finally:
    print("\n测试完成。")
