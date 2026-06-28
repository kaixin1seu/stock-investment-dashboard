import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import MiniTrendChart from '../charts/MiniTrendChart'

const MarketOverview = () => {
  // 生成随机趋势数据
  const generateTrendData = (positive: boolean, count = 10) => {
    const data: number[] = []
    let value = 100
    for (let i = 0; i < count; i++) {
      const change = positive ? (Math.random() * 3 - 0.5) : (Math.random() * -3 + 0.5)
      value *= (1 + change / 100)
      data.push(value)
    }
    return data
  }

  const marketData = [
    { symbol: '上证指数', value: 3250.42, change: '+1.23%', trend: 'up', trendData: generateTrendData(true) },
    { symbol: '深证成指', value: 10450.12, change: '+0.89%', trend: 'up', trendData: generateTrendData(true) },
    { symbol: '创业板指', value: 2150.33, change: '-0.34%', trend: 'down', trendData: generateTrendData(false) },
    { symbol: '沪深300', value: 3850.67, change: '+2.15%', trend: 'up', trendData: generateTrendData(true) },
    { symbol: '中证500', value: 5450.21, change: '+0.56%', trend: 'up', trendData: generateTrendData(true) },
    { symbol: '恒生指数', value: 16500.78, change: '-1.22%', trend: 'down', trendData: generateTrendData(false) },
  ]

  const topGainers = [
    { symbol: '600000', name: '浦发银行', change: '+5.67%', trendData: generateTrendData(true) },
    { symbol: '000001', name: '平安银行', change: '+4.23%', trendData: generateTrendData(true) },
    { symbol: '600036', name: '招商银行', change: '+3.89%', trendData: generateTrendData(true) },
  ]

  const topLosers = [
    { symbol: '000858', name: '五粮液', change: '-3.45%', trendData: generateTrendData(false) },
    { symbol: '000002', name: '万科A', change: '-2.78%', trendData: generateTrendData(false) },
    { symbol: '600036', name: '贵州茅台', change: '-1.96%', trendData: generateTrendData(false) },
  ]

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'up': return <TrendingUp className="w-4 h-4 text-success" />
      case 'down': return <TrendingDown className="w-4 h-4 text-danger" />
      default: return <Minus className="w-4 h-4 text-text-muted" />
    }
  }

  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">市场概览</h2>
        <div className="flex space-x-2">
          <button className="px-4 py-2 glass-panel hover:bg-white/5 transition-colors">实时</button>
          <button className="px-4 py-2 glass-panel hover:bg-white/5 transition-colors">日线</button>
          <button className="px-4 py-2 glass-panel hover:bg-white/5 transition-colors">周线</button>
        </div>
      </div>
      
      {/* 主要指数 */}
      <div className="mb-8">
        <h3 className="text-lg font-semibold mb-4">主要指数</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {marketData.map((item, index) => (
            <div key={index} className="glass-panel p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-text-secondary">{item.symbol}</span>
                {getTrendIcon(item.trend)}
              </div>
              <div className="text-2xl font-bold mb-2">{item.value.toLocaleString()}</div>
              <div className="mb-2">
                <MiniTrendChart 
                  data={item.trendData} 
                  positive={item.trend === 'up'} 
                  height={30}
                />
              </div>
              <div className={`text-sm ${item.trend === 'up' ? 'text-success' : item.trend === 'down' ? 'text-danger' : 'text-text-muted'}`}>
                {item.change}
              </div>
            </div>
          ))}
        </div>
      </div>
      
      {/* 涨跌榜 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="glass-panel p-4">
          <h3 className="text-lg font-semibold mb-4 text-success">涨幅榜</h3>
          <div className="space-y-3">
            {topGainers.map((stock, index) => (
              <div key={index} className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
                <div className="flex-1">
                  <div className="font-medium">{stock.symbol}</div>
                  <div className="text-sm text-text-muted">{stock.name}</div>
                </div>
                <div className="w-16 mx-2">
                  <MiniTrendChart 
                    data={stock.trendData} 
                    positive={true} 
                    height={24}
                  />
                </div>
                <div className="text-success font-bold">{stock.change}</div>
              </div>
            ))}
          </div>
        </div>
        
        <div className="glass-panel p-4">
          <h3 className="text-lg font-semibold mb-4 text-danger">跌幅榜</h3>
          <div className="space-y-3">
            {topLosers.map((stock, index) => (
              <div key={index} className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
                <div className="flex-1">
                  <div className="font-medium">{stock.symbol}</div>
                  <div className="text-sm text-text-muted">{stock.name}</div>
                </div>
                <div className="w-16 mx-2">
                  <MiniTrendChart 
                    data={stock.trendData} 
                    positive={false} 
                    height={24}
                  />
                </div>
                <div className="text-danger font-bold">{stock.change}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default MarketOverview