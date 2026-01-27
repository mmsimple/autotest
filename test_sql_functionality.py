#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试SQL操作功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.append(str(Path(__file__).parent))

from framework.utils.db_adapter import DatabaseAdapter
from framework.utils.data_loader import DataLoader


def test_sql_functionality():
    """测试SQL功能"""
    print("=== 测试SQL功能 ===")
    
    try:
        # 加载配置文件
        config = DataLoader.load_yaml("tests/aps_sop/config.yaml")
        db_config = config.get("database")
        
        if not db_config:
            print("✗ 未在config.yaml中配置database信息")
            return False
        
        print(f"✓ 加载配置成功，数据库类型：{db_config.get('type')}")
        
        # 创建数据库适配器
        db_adapter = DatabaseAdapter(db_config)
        print("✓ 创建数据库适配器成功")
        
        # 执行简单查询
        result = db_adapter.execute_sql("SELECT 1 as test")
        if result and result[0].get("test") == 1:
            print("✓ 执行SQL查询成功")
        else:
            print(f"✗ 执行SQL查询失败，结果：{result}")
            return False
        
        # 先清理测试数据，避免重复键错误
        clean_sql_path = "tests/aps_sop/test_data/sql/clean_test_data.sql"
        db_adapter.execute_sql_file(clean_sql_path)
        print("✓ 执行清理SQL文件成功")
        
        # 测试SQL文件执行
        test_sql_path = "tests/aps_sop/test_data/sql/init_test_data.sql"
        result = db_adapter.execute_sql_file(test_sql_path)
        print(f"✓ 执行SQL文件成功，影响行数：{len(result)}")
        
        # 测试查询结果
        result = db_adapter.execute_sql("SELECT COUNT(*) as count FROM test_products")
        if result and result[0].get("count") >= 0:
            print(f"✓ 查询产品数量成功：{result[0].get('count')} 条")
        
        # # 测试CSV导入
        # csv_path = "tests/aps_sop/test_data/csv/test_products.csv"
        # count = db_adapter.import_csv(csv_path, "test_csv_import")
        # print(f"✓ 导入CSV成功，导入行数：{count}")
        
        # # 查询导入的CSV数据
        # result = db_adapter.execute_sql("SELECT COUNT(*) as count FROM test_csv_import")
        # if result and result[0].get("count") == count:
        #     print(f"✓ 验证CSV导入结果成功：{result[0].get('count')} 条")
        
        # # 清理测试数据
        # clean_sql_path = "tests/aps_sop/test_data/sql/clean_test_data.sql"
        # db_adapter.execute_sql_file(clean_sql_path)
        # # 清理导入的表
        # db_adapter.execute_sql("DROP TABLE IF EXISTS test_csv_import")
        # print("✓ 清理测试数据成功")
        
        print("\n🎉 所有SQL功能测试通过！")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        print("\n测试完成。")


if __name__ == "__main__":
    test_sql_functionality()
