import { BacktestConfig, BacktestResult, StrategyConfig, SimulationConfig } from '../../types/friendly'

// 模拟延迟
const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms))

// 模拟API响应
const mockBacktestResult: BacktestResult = {
  id: 'bt_001',
  strategyId: 'str_001',
  name: 'MA交叉策略回测',
  startDate: '2024-01-01',
  endDate: '2025-01-01',
  initialCapital: 100000,
  finalCapital: 124560,
  totalReturn: 24.56,
  annualReturn: 24.56,
  sharpeRatio: 1.85,
  maxDrawdown: -12.3,
  winRate: 68.5,
  totalTrades: 125,
  profitFactor: 2.41,
  createdAt: '2026-01-11T14:30:00Z',
  equityCurve: Array.from({ length: 100 }, (_, i) => ({
    date: `2024-${Math.floor(i/30)+1}-${(i%30)+1}`,
    value: 100000 * (1 + 0.005 * i)
  })),
  tradeHistory: [
    {
      id: 't001',
      symbol: '600000',
      action: 'buy' as const,
      price: 12.45,
      quantity: 1000,
      timestamp: '2024-03-15T10:30:00Z',
      profit: 2.3
    },
    {
      id: 't002',
      symbol: '000001',
      action: 'sell' as const,
      price: 15.78,
      quantity: 800,
      timestamp: '2024-03-20T14:15:00Z',
      profit: 1.8
    }
  ]
}

export const friendlyApi = {
  // 策略相关
  strategies: {
    async list() {
      await delay(500)
      return [
        { id: 'str_001', name: 'MA交叉策略', description: '基于移动平均线交叉的简单策略', createdAt: '2026-01-10' },
        { id: 'str_002', name: 'RSI超卖策略', description: '利用RSI指标的超卖信号', createdAt: '2026-01-09' },
        { id: 'str_003', name: '布林带突破策略', description: '布林带上下轨突破交易', createdAt: '2026-01-08' }
      ]
    },

    async create(config: StrategyConfig) {
      await delay(800)
      return { id: 'str_new', ...config, createdAt: new Date().toISOString() }
    },

    async update(id: string, config: Partial<StrategyConfig>) {
      await delay(600)
      return { id, ...config }
    },

    async delete(id: string) {
      await delay(300)
      return { success: true }
    }
  },

  // 回测相关
  backtests: {
    async run(config: BacktestConfig) {
      await delay(2000)
      return {
        ...mockBacktestResult,
        id: `bt_${Date.now()}`,
        name: config.name || '新回测',
        startDate: config.startDate,
        endDate: config.endDate,
        initialCapital: config.initialCapital
      }
    },

    async list() {
      await delay(500)
      return [
        { ...mockBacktestResult, id: 'bt_001' },
        { ...mockBacktestResult, id: 'bt_002', name: 'RSI策略回测', totalReturn: 18.3 },
        { ...mockBacktestResult, id: 'bt_003', name: '布林带策略回测', totalReturn: 32.1 }
      ]
    },

    async get(id: string) {
      await delay(300)
      return { ...mockBacktestResult, id }
    },

    async delete(id: string) {
      await delay(300)
      return { success: true }
    }
  },

  // 模拟交易相关
  simulations: {
    async create(config: SimulationConfig) {
      await delay(800)
      return { id: 'sim_new', ...config, status: 'running', createdAt: new Date().toISOString() }
    },

    async list() {
      await delay(500)
      return [
        { id: 'sim_001', name: '保守策略组合', status: 'active', profit: 24500, change: '+3.2%' },
        { id: 'sim_002', name: '成长股策略', status: 'paused', profit: -12500, change: '-1.8%' },
        { id: 'sim_003', name: '技术指标策略', status: 'active', profit: 56700, change: '+5.6%' }
      ]
    },

    async control(id: string, action: 'start' | 'pause' | 'stop') {
      await delay(300)
      return { success: true, action }
    }
  },

  // 市场数据
  market: {
    async overview() {
      await delay(400)
      return {
        indices: [
          { symbol: '上证指数', value: 3250.42, change: '+1.23%', trend: 'up' },
          { symbol: '深证成指', value: 10450.12, change: '+0.89%', trend: 'up' },
          { symbol: '创业板指', value: 2150.33, change: '-0.34%', trend: 'down' }
        ],
        topGainers: [
          { symbol: '600000', name: '浦发银行', change: '+5.67%' },
          { symbol: '000001', name: '平安银行', change: '+4.23%' }
        ],
        topLosers: [
          { symbol: '000858', name: '五粮液', change: '-3.45%' },
          { symbol: '000002', name: '万科A', change: '-2.78%' }
        ]
      }
    }
  }
}

// 示例数据用于开发
export const mockBacktestResults = [
  { ...mockBacktestResult, id: 'bt_001' },
  { ...mockBacktestResult, id: 'bt_002', name: 'RSI策略回测', totalReturn: 18.3 },
  { ...mockBacktestResult, id: 'bt_003', name: '布林带策略回测', totalReturn: 32.1 }
]