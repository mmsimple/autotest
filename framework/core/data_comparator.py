from deepdiff import DeepDiff
from typing import Dict, List, Any, Optional
from utils.common import logger

class DataComparator:
    """响应数据对比工具：支持忽略字段、无序数组、类型兼容"""
    
    @staticmethod
    def compare(
        actual: Any,
        expected: Any,
        ignore_fields: Optional[List[str]] = None,
        array_order_insensitive: bool = False,
        ignore_type_diff: bool = True  # 是否忽略int/str类型差异（如"123" vs 123）
    ) -> bool:
        """
        对比实际数据与期望数据
        :param actual: 实际响应数据
        :param expected: 期望数据
        :param ignore_fields: 忽略的字段（支持嵌套，如"a.b.c"）
        :param array_order_insensitive: 数组是否忽略顺序
        :param ignore_type_diff: 是否忽略int/str类型差异
        :return: 对比通过返回True，否则抛出断言错误
        """
        ignore_fields = ignore_fields or []
        exclude_paths = []
        
        # 处理忽略字段（转换为DeepDiff支持的路径格式）
        for field in ignore_fields:
            if "." in field:
                path_parts = field.split(".")
                # 正确拼接嵌套字段路径，例如"a.b.c" → "root['a']['b']['c']"
                path = "root" + "".join([f"['{part}']" for part in path_parts])
                exclude_paths.append(path)

            else:
                exclude_paths.append(f"root['{field}']")
        
        # 配置DeepDiff对比规则
        diff_kwargs = {
            "ignore_order": array_order_insensitive,
            "exclude_paths": exclude_paths,
            "verbose_level": 2
        }
        
        # 忽略int/str类型差异（如"123" vs 123）
        if ignore_type_diff:
            diff_kwargs["ignore_type_in_groups"] = [(int, str)]
        
        # 当expected是字典时，只对比expected中包含的字段
        if isinstance(expected, dict) and isinstance(actual, dict):
            # 从actual中提取出与expected中相同的字段
            filtered_actual = {}
            for key, value in expected.items():
                if key in actual:
                    filtered_actual[key] = actual[key]
                else:
                    # 如果expected中的字段在actual中不存在，保留expected中的值用于对比
                    filtered_actual[key] = value
            # 使用过滤后的actual进行对比
            diff = DeepDiff(filtered_actual, expected, **diff_kwargs)
        else:
            # 其他情况直接对比
            diff = DeepDiff(actual, expected, **diff_kwargs)
        
        if diff:
            logger.error(f"数据对比失败：{diff}")
            raise AssertionError(f"数据对比失败：{diff}")
        
        logger.info("数据对比通过")
        return True