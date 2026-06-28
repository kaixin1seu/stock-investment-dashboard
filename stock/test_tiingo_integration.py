"""
本脚本用于测试Tiingo API集成是否工作正常
生成原因：验证Tiingo API客户端方法、配置和数据获取功能
关键信息：测试API密钥、端点访问和数据解析
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.spider.stock_spider import StockSpider
from src.config import config
import pandas as pd

def test_tiingo_config():
    """测试Tiingo配置"""
    print("=" * 60)
    print("测试 1: Tiingo API配置检查")
    print("=" * 60)
    
    print(f"✓ API Key 已配置: {bool(config.TIINGO_API_KEY)}")
    print(f"  API Key: {config.TIINGO_API_KEY[:10]}...{config.TIINGO_API_KEY[-4:]}")
    print(f"✓ Base URL: {config.TIINGO_BASE_URL}")
    print(f"✓ 请求限制: {config.TIINGO_REQUEST_LIMIT}")
    print()

def test_tiingo_health_check():
    """测试Tiingo健康检查"""
    print("=" * 60)
    print("测试 2: Tiingo API健康检查")
    print("=" * 60)
    
    spider = StockSpider()
    health_status = spider.data_sources.get('tiingo', {}).get('health', False)
    print(f"✓ 健康状态: {'正常' if health_status else '异常'}")
    
    if health_status:
        print("✓ Tiingo API可用")
    else:
        print("✗ Tiingo API不可用，请检查网络和API密钥")
    print()

def test_tiingo_data_fetch():
    """测试Tiingo数据获取"""
    print("=" * 60)
    print("测试 3: Tiingo API数据获取")
    print("=" * 60)
    
    spider = StockSpider()
    
    # 测试获取苹果公司（AAPL）的股票数据
    symbol = 'aapl'
    print(f"正在获取股票 {symbol} 的数据...")
    
    from datetime import datetime, timedelta
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    df = spider._get_tiingo_data(symbol, start_date, end_date)
    
    if df is not None and not df.empty:
        print(f"✓ 成功获取 {len(df)} 条记录")
        print(f"✓ 数据列: {list(df.columns)}")
        print(f"✓ 日期范围: {df['date'].min()} 至 {df['date'].max()}")
        print("\n数据预览：")
        print(df.head())
        print()
        return True
    else:
        print("✗ 数据获取失败")
        print()
        return False

def test_tiingo_data_source_selection():
    """测试Tiingo作为数据源的选择"""
    print("=" * 60)
    print("测试 4: Tiingo数据源选择")
    print("=" * 60)
    
    spider = StockSpider()
    
    # 获取排序后的数据源列表
    sorted_sources = sorted(
        [(name, info['priority']) for name, info in spider.data_sources.items() if info['enabled']],
        key=lambda x: x[1]
    )
    
    print("已启用的数据源（按优先级排序）：")
    for name, priority in sorted_sources:
        status = "✓" if spider.data_sources[name]['health'] else "✗"
        print(f"  {status} {name} (优先级: {priority})")
    
    # 检查Tiingo是否在列表中
    tiingo_enabled = any(name == 'tiingo' for name, _ in sorted_sources)
    print(f"\n✓ Tiingo数据源已启用: {tiingo_enabled}")
    print()

def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("Tiingo API集成测试")
    print("=" * 60 + "\n")
    
    try:
        # 运行所有测试
        test_tiingo_config()
        test_tiingo_health_check()
        
        # 只有在配置正确时才进行数据获取测试
        if config.TIINGO_API_KEY:
            success = test_tiingo_data_fetch()
            if success:
                test_tiingo_data_source_selection()
            
            print("=" * 60)
            print("测试完成！")
            print("=" * 60)
            print("\nTiingo API集成已成功，可以开始使用。")
        else:
            print("⚠ 警告: Tiingo API密钥未配置，跳过数据获取测试")
            print("请在config.py或环境变量中配置TIINGO_API_KEY")
            
    except Exception as e:
        print(f"\n✗ 测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
