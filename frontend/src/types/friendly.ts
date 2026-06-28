// 策略配置
export interface StrategyConfig {
  id?: string
  name: string
  description: string
  nodes: FlowNode[]
  edges: FlowEdge[]
  parameters?: Record<string, any>
  createdAt?: string
}

// 回测配置
export interface BacktestConfig {
  strategyId: string
  name?: string
  startDate: string
  endDate: string
  initialCapital: number
  commissionRate?: number
  slippage?: number
}

// 回测结果
export interface BacktestResult {
  id: string
  strategyId: string
  name: string
  startDate: string
  endDate: string
  initialCapital: number
  finalCapital: number
  totalReturn: number
  annualReturn: number
  sharpeRatio: number
  maxDrawdown: number
  winRate: number
  totalTrades: number
  profitFactor: number
  createdAt: string
  equityCurve: EquityPoint[]
  tradeHistory: Trade[]
}

// 模拟交易配置
export interface SimulationConfig {
  strategyId: string
  name: string
  initialCapital: number
  riskLevel?: 'low' | 'medium' | 'high'
}

// 流程节点
export interface FlowNode {
  id: string
  type: string
  position: { x: number, y: number }
  data: {
    label: string
    [key: string]: any
  }
}

// 流程边
export interface FlowEdge {
  id: string
  source: string
  target: string
  animated?: boolean
}

// 权益曲线点
export interface EquityPoint {
  date: string
  value: number
}

// 交易记录
export interface Trade {
  id: string
  symbol: string
  action: 'buy' | 'sell'
  price: number
  quantity: number
  timestamp: string
  profit: number
}

// 市场数据
export interface MarketOverview {
  indices: MarketIndex[]
  topGainers: StockChange[]
  topLosers: StockChange[]
}

export interface MarketIndex {
  symbol: string
  value: number
  change: string
  trend: 'up' | 'down' | 'flat'
}

export interface StockChange {
  symbol: string
  name: string
  change: string
}

// 用户工作区
export interface Workspace {
  strategies: StrategyConfig[]
  backtests: BacktestResult[]
  simulations: Array<{
    id: string
    name: string
    status: 'active' | 'paused' | 'stopped'
    profit: number
    change: string
  }>
}