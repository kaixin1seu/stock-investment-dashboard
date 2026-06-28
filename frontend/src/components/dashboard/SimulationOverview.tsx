import { Wallet, TrendingUp, TrendingDown, BarChart3 } from 'lucide-react'

const SimulationOverview = () => {
  const simulations = [
    { id: 1, name: '保守策略组合', profit: 24500, change: '+3.2%', status: 'active' },
    { id: 2, name: '成长股策略', profit: -12500, change: '-1.8%', status: 'paused' },
    { id: 3, name: '技术指标策略', profit: 56700, change: '+5.6%', status: 'active' },
  ]

  const totalProfit = simulations.reduce((sum, sim) => sum + sim.profit, 0)
  const activeSimulations = simulations.filter(sim => sim.status === 'active').length

  return (
    <div className="glass-card p-6 h-full">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">模拟交易概览</h2>
        <Wallet className="w-6 h-6 text-primary-500" />
      </div>
      
      {/* 汇总数据 */}
      <div className="mb-8">
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div className="glass-panel p-4">
            <div className="text-text-muted text-sm">总盈亏</div>
            <div className={`text-2xl font-bold ${totalProfit >= 0 ? 'text-success' : 'text-danger'}`}>
              ¥{totalProfit.toLocaleString()}
            </div>
          </div>
          <div className="glass-panel p-4">
            <div className="text-text-muted text-sm">活跃策略</div>
            <div className="text-2xl font-bold">{activeSimulations}</div>
          </div>
        </div>
        
        <div className="glass-panel p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-text-muted">日收益率</span>
            <span className="text-success font-bold">+1.42%</span>
          </div>
          <div className="h-2 bg-white/10 rounded-full overflow-hidden">
            <div className="h-full bg-success w-1/2"></div>
          </div>
        </div>
      </div>
      
      {/* 策略列表 */}
      <div>
        <h3 className="text-lg font-semibold mb-4">我的策略</h3>
        <div className="space-y-3">
          {simulations.map((sim) => (
            <div key={sim.id} className="glass-panel p-4">
              <div className="flex items-center justify-between mb-2">
                <h4 className="font-medium">{sim.name}</h4>
                <div className={`px-2 py-1 rounded text-xs ${sim.status === 'active' ? 'bg-success/20 text-success' : 'bg-warning/20 text-warning'}`}>
                  {sim.status === 'active' ? '运行中' : '已暂停'}
                </div>
              </div>
              
              <div className="flex items-center justify-between">
                <div className={`text-xl font-bold ${sim.profit >= 0 ? 'text-success' : 'text-danger'}`}>
                  ¥{sim.profit.toLocaleString()}
                </div>
                <div className={`flex items-center space-x-1 ${sim.change.startsWith('+') ? 'text-success' : 'text-danger'}`}>
                  {sim.change.startsWith('+') ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                  <span>{sim.change}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
        
        <button className="w-full mt-6 glass-panel py-3 hover:bg-white/5 transition-colors font-medium">
          查看所有模拟交易 →
        </button>
      </div>
    </div>
  )
}

export default SimulationOverview