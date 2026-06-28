#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Akshare数据源集成
"""

import sys
import os
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.spider.stock_spider import StockSpider

def test_akshare_integration():
    """测试Akshare数据源集成"""
    print("=" * 50)
    print("测试Akshare数据源集成")
    print("=" * 50)
    
    try:
        # 创建StockSpider实例
        spider = StockSpider()
        print("✅ StockSpider实例创建成功")
        
        # 测试获取单只股票数据
        symbol = "600000"
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        print(f"\n📊 测试获取股票 {symbol} 数据（最近30天）")
        print(f"开始日期：{start_date.strftime('%Y-%m-%d')}")
        print(f"结束日期：{end_date.strftime('%Y-%m-%d')}")
        
        # 直接调用_get_akshare_data方法测试
        df = spider._get_akshare_data(symbol, start_date, end_date)
        
        if df is not None and not df.empty:
            print(f"✅ Akshare数据获取成功，共 {len(df)} 条记录")
            print("\n📋 数据样例：")
            print(df.head())
            print("\n📊 数据统计：")
            print(f"日期范围：{df['date'].min()} 到 {df['date'].max()}")
            print(f"收盘价范围：{df['close'].min():.2f} 到 {df['close'].max():.2f}")
            return True
        else:
            print("❌ Akshare数据获取失败")
            return False
            
    except Exception as e:
        print(f"❌ 测试过程中发生错误：{str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_stock_spider_main_flow():
    """测试StockSpider主流程（包括Akshare作为备选数据源）"""
    print("\n" + "=" * 50)
    print("测试StockSpider主流程")
    print("=" * 50)
    
    try:
        # 创建StockSpider实例
        spider = StockSpider()
        
        # 测试获取股票数据（主流程）
        symbol = "600000"
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        
        print(f"\n📊 测试主流程获取股票 {symbol} 数据（最近7天）")
        
        # 调用主方法，这将依次尝试tushare、baostock、akshare和网页爬虫
        df = spider.get_stock_data(symbol, start_date, end_date)
        
        if df is not None and not df.empty:
            print(f"✅ 主流程数据获取成功，共 {len(df)} 条记录")
            print("\n📋 数据样例：")
            print(df.head())
            return True
        else:
            print("❌ 主流程数据获取失败")
            return False
            
    except Exception as e:
        print(f"❌ 测试过程中发生错误：{str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # 运行测试
    akshare_test = test_akshare_integration()
    main_flow_test = test_stock_spider_main_flow()
    
    print("\n" + "=" * 50)
    print("测试结果汇总")
    print("=" * 50)
    print(f"Akshare集成测试：{'✅ 通过' if akshare_test else '❌ 失败'}")
    print(f"主流程测试：{'✅ 通过' if main_flow_test else '❌ 失败'}")
    
    if akshare_test and main_flow_test:
        print("\n🎉 所有测试通过！Akshare数据源集成成功！")
        sys.exit(0)
    else:
        print("\n❌ 部分测试失败，请检查代码")
        sys.exit(1)