#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据源配置
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.append(str(Path(__file__).parent))

from src.spider.stock_spider import StockSpider

def test_datasource_config():
    """
    测试数据源配置
    """
    print("=== 测试数据源配置 ===")
    
    # 创建StockSpider实例，但不预加载数据
    spider = StockSpider()
    
    print("\n1. 数据源配置:")
    for source, config in spider.data_sources.items():
        print(f"   {source}: 启用={config['enabled']}, 优先级={config['priority']}, 健康={config['health']}")
    
    print("\n2. 排序后的数据源:")
    sorted_sources = spider._get_sorted_data_sources()
    print(f"   {sorted_sources}")
    
    print("\n3. 数据源API初始化状态:")
    print(f"   Tushare API: {'可用' if spider.ts_api else '不可用'}")
    print(f"   Baostock API: {'可用' if spider.bs_api else '不可用'}")
    print(f"   Akshare API: {'可用' if spider.ak_api else '不可用'}")
    print(f"   Sina API会话: {'已初始化' if hasattr(spider, 'sina_api') else '未初始化'}")
    print(f"   Yahoo API会话: {'已初始化' if hasattr(spider, 'yahoo_api') else '未初始化'}")
    
    print("\n4. API请求统计:")
    print(f"   请求统计: {spider.api_request_stats}")
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_datasource_config()
