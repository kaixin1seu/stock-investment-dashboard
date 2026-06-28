from src.spider.stock_spider import StockSpider

if __name__ == "__main__":
    # 初始化爬虫
    spider = StockSpider()
    
    # 获取股票数据（示例：浦发银行，代码600000）
    df = spider.get_stock_data('600000')
    
    if df is not None:
        print("\n数据获取成功！")
        print(f"数据形状：{df.shape}")
        print("\n数据前5行：")
        print(df.head())
        print("\n数据后5行：")
        print(df.tail())
    else:
        print("数据获取失败！")
