import { Target, Zap, Shield, TrendingUp, Clock, DollarSign } from 'lucide-react'

const PerformanceMetrics = () => {
  const metrics = [
    { icon: Target, label: '胜率', value: '68.5%', change: '+2.3%', color: 'text-success' },
    { icon: Zap, label: '年化收益', value: '24.8%', change: '+1.7%', color: 'text-success' },
    { icon: Shield, label: '最大回撤', value: '-12.3%', change: '-0.8%', color: 'text-danger' },
    { icon: TrendingUp, label: '夏普比率', value: '1.85', change: '+0.12', color: 'text-success' },
    { icon: Clock, label: '平均持仓', value: '5.2天', change: '-0.3天', color: 'text-warning' },
    { icon: DollarSign, label: '盈亏比', value: '2.41', change: '+0.15', color: 'text-success' },
  ]

  const recentTrades = [
    { symbol: '600000', action: '买入', price: 12.45, quantity: 1000, profit: '+2.3%' },
    { symbol: '000001', action: '卖出', price: 15.78, quantity: 800, profit: '+1.8%' },
    { symbol: '600036', action: '买入', price: 32.12, quantity: 500, profit: '-0.5%' },
    { symbol: '000858', action: '卖出', price: 145.67, quantity: 200, profit: '+3.2%' },
  ]

  return (
    <div className="glass-card p-6">
      <h2 className="text-2xl font-bold mb-6">性能指标</h2>
      
      {/* 指标卡片 */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-8">
        {metrics.map((metric, index) => (
          <div key={index} className="glass-panel p-4">
            <div className="flex items-center space-x-2 mb-3">
              <metric.icon className={`w-5 h-5 ${metric.color}`} />
              <span className="text-text-muted">{metric.label}</span>
            </div>
            <div className="text-2xl font-bold mb-1">{metric.value}</div>
            <div className={`text-sm ${metric.change.startsWith('+') ? 'text-success' : metric.change.startsWith('-') ? 'text-danger' : 'text-text-muted'}`}>
              {metric.change}
            </div>
          </div>
        ))}
      </div>
      
      {/* 近期交易 */}
      <div>
        <h3 className="text-lg font-semibold mb-4">近期交易</h3>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="text-left text-text-muted border-b border-white/10">
                <th className="pb-3">股票</th>
                <th className="pb-3">操作</th>
                <th className="pb-3">价格</th>
                <th className="pb-3">数量</th>
                <th className="pb-3">盈亏</th>
              </tr>
            </thead>
            <tbody>
              {recentTrades.map((trade, index) => (
                <tr key={index} className="border-b border-white/5 last:border-0">
                  <td className="py-3">
                    <div className="font-medium">{trade.symbol}</div>
                  </td>
                  <td className="py-3">
                    <span className={`px-2 py-1 rounded text-xs ${trade.action === '买入' ? 'bg-success/20 text-success' : 'bg-danger/20 text-danger'}`}>
                      {trade.action}
                    </span>
                  </td>
                  <td className="py-3">¥{trade.price.toFixed(2)}</td>
                  <td className="py-3">{trade.quantity.toLocaleString()}</td>
                  <td className="py-3">
                    <span className={trade.profit.startsWith('+') ? 'text-success' : 'text-danger'}>
                      {trade.profit}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        
        <div className="mt-6 flex items-center justify-between text-sm text-text-muted">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-1">
              <div className="w-2 h-2 bg-success rounded-full"></div>
              <span>买入信号：3</span>
            </div>
            <div className="flex items-center space-x-1">
              <div className="w-2 h-2 bg-danger rounded-full"></div>
              <span>卖出信号：2</span>
            </div>
          </div>
          <button className="text-primary-500 hover:text-primary-400 transition-colors">
            查看完整交易记录 →
          </button>
        </div>
      </div>
    </div>
  )
}

export default PerformanceMetrics