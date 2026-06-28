from src.spider.stock_spider import StockSpider

# Initialize the spider in a way that doesn't try to fetch data
spider = StockSpider()

# Print available data sources
print('Available data sources:', list(spider.data_sources.keys()))

# Print health status of each source
print('\nData source health status:')
for source_name, info in spider.data_sources.items():
    print(f'{source_name}: Health={info.get("health", "unknown")}, Priority={info.get("priority", "unknown")}')

# Test the source selection logic without data fetching
print('\nTesting source selection logic...')
# Sort sources by health and priority
sorted_sources = sorted(
    spider.data_sources.items(),
    key=lambda x: (-x[1].get('health', 0), x[1].get('priority', 999))
)
print('Sorted sources by health and priority:')
for source_name, info in sorted_sources:
    print(f'  {source_name}: Health={info.get("health", "unknown")}, Priority={info.get("priority", "unknown")}')