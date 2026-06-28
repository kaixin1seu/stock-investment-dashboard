from src.spider.stock_spider import StockSpider

# Initialize the spider
spider = StockSpider()

# Print available data sources
print('Available data sources:', list(spider.data_sources.keys()))

# Print health status of each source
print('\nData source health status:')
for source_name, info in spider.data_sources.items():
    print(f'{source_name}: Health={info.get("health", "unknown")}, Priority={info.get("priority", "unknown")}')

# Test dynamic source selection
print('\nTesting dynamic source selection...')
selected_source = spider._select_best_source()
print(f'Selected best source: {selected_source}')