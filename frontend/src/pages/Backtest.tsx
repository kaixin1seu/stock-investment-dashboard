import { useState } from 'react'
import { LineChart, BarChart3, Activity, TrendingUp } from 'lucide-react'
import EquityCurveChart from '../components/charts/EquityCurveChart'
import DrawdownChart from '../components/charts/DrawdownChart'
import TradeDetailsChart from '../components/charts/TradeDetailsChart'
import PerformanceRadarChart from '../components/charts/PerformanceRadarChart'
import { 
  generateEquityData, 
  generateDrawdownData, 
  generateTradeData, 
  generatePerformanceData 
} from '../utils/mockData'

const Backtest = () => {
  const [activeTab, setActiveTab] = useState<'equity' | 'drawdown' | 'trades' | 'performance'>('equity')
  
  // 模拟数据
  const equityData = generateEquityData()
  const drawdownData = generateDrawdownData()
  const tradeData = generateTradeData()
  const performanceData = generatePerformanceData()
  
  const tabs = [
    { id: 'equity', label: '收益曲线', icon: <LineChart className="w-4 h-4" /> },
    { id: 'drawdown', label: '回撤分析', icon: <TrendingUp className="w-4 h-4" /> },
    { id: 'trades', label: '交易详情', icon: <BarChart3 className="w-4 h-4" /> },
    { id: 'performance', label: '绩效指标', icon: <Activity className="w-4 h-4" /> },
  ]

  return (
    <div className="space-y-6">
      {/* 顶部标题和操作 */}
      <div className="glass-card p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-3xl font-bold">策略回测</h1>
            <p className="text-text-muted">配置参数并运行策略历史回测</p>
          </div>
          <button className="bg-gradient-to-r from-primary-500 to-secondary-500 text-white px-6 py-3 rounded-lg hover:opacity-90 transition-opacity flex items-center space-x-2">
            <LineChart className="w-4 h-4" />
            <span>运行回测</span>
          </button>
        </div>
        
        {/* 回测配置卡片 */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 mb-6">
          <div className="glass-panel p-4">
            <label className="block text-text-muted text-sm mb-2">初始资金</label>
            <input 
              type="number" 
              className="w-full bg-transparent text-2xl font-bold focus:outline-none" 
              defaultValue="100000" 
            />
          </div>
          <div className="glass-panel p-4">
            <label className="block text-text-muted text-sm mb-2">时间范围</label>
            <select className="w-full bg-transparent text-lg focus:outline-none">
              <option>最近一年</option>
              <option>最近三年</option>
              <option>最近五年</option>
            </select>
          </div>
          <div className="glass-panel p-4">
            <label className="block text-text-muted text-sm mb-2">手续费率</label>
            <div className="flex items-center space-x-2">
              <input 
                type="range" 
                min="0" 
                max="0.5" 
                step="0.01" 
                defaultValue="0.1" 
                className="flex-1"
              />
              <span className="text-sm">0.1%</span>
            </div>
          </div>
          <div className="glass-panel p-4">
            <label className="block text-text-muted text-sm mb-2">滑点设置</label>
            <div className="flex items-center space-x-2">
              <input 
                type="range" 
                min="0" 
                max="1" 
                step="0.01" 
                defaultValue="0.05" 
                className="flex-1"
              />
              <span className="text-sm">0.05%</span>
            </div>
          </div>
        </div>
      </div>
      
      {/* 图表展示区域 */}
      <div className="grid grid-cols-12 gap-6">
        {/* 左侧图表区域 */}
        <div className="col-span-8">
          <div className="glass-card p-6">
            {/* 图表标签页 */}
            <div className="flex space-x-2 mb-6">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                    activeTab === tab.id 
                      ? 'bg-primary-500/20 text-primary-500' 
                      : 'hover:bg-white/5'
                  }`}
                >
                  {tab.icon}
                  <span>{tab.label}</span>
                </button>
              ))}
            </div>
            
            {/* 图表内容 */}
            <div className="h-[400px]">
              {activeTab === 'equity' && (
                <EquityCurveChart data={equityData} height={350} />
              )}
              {activeTab === 'drawdown' && (
                <DrawdownChart data={drawdownData} height={350} />
              )}
              {activeTab === 'trades' && (
                <TradeDetailsChart trades={tradeData} height={350} />
              )}
              {activeTab === 'performance' && (
                <PerformanceRadarChart data={performanceData} height={350} />
              )}
            </div>
          </div>
        </div>
        
        {/* 右侧关键指标 */}
        <div className="col-span-4">
          <div className="glass-card p-6 space-y-6">
            <h2 className="text-xl font-bold">关键绩效指标</h2>
            
            <div className="space-y-4">
              <div className="glass-panel p-4">
                <div className="text-text-muted text-sm mb-1">总收益率</div>
                <div className="text-3xl font-bold text-success">+42.3%</div>
              </div>
              
              <div className="glass-panel p-4">
                <div className="text-text-muted text-sm mb-1">年化收益率</div>
                <div className="text-3xl font-bold text-primary-500">+28.7%</div>
              </div>
              
              <div className="glass-panel p-4">
                <div className="text-text-muted text-sm mb-1">最大回撤</div>
                <div className="text-3xl font-bold text-danger">-15.2%</div>
              </div>
              
              <div className="glass-panel p-4">
                <div className="text-text-muted text-sm mb-1">夏普比率</div>
                <div className="text-3xl font-bold text-secondary-500">2.45</div>
              </div>
            </div>
            
            <div className="glass-panel p-4">
              <h3 className="font-semibold mb-3">交易统计</h3>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <div className="text-text-muted text-xs">总交易次数</div>
                  <div className="text-lg font-bold">156</div>
                </div>
                <div>
                  <div className="text-text-muted text-xs">胜率</div>
                  <div className="text-lg font-bold text-success">64.2%</div>
                </div>
                <div>
                  <div className="text-text-muted text-xs">平均持仓</div>
                  <div className="text-lg font-bold">12.3天</div>
                </div>
                <div>
                  <div className="text-text-muted text-xs">盈亏比</div>
                  <div className="text-lg font-bold text-primary-500">1.85</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Backtest