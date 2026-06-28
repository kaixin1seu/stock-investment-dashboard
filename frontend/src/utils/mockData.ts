// 模拟回测数据生成工具

// 本地类型定义（避免循环依赖）
interface EquityPoint {
  date: string
  value: number
}

interface DrawdownPoint {
  date: string
  drawdown: number
}

interface Trade {
  date: string
  symbol: string
  side: 'buy' | 'sell'
  quantity: number
  price: number
  profit?: number
}

interface PerformanceMetric {
  metric: string
  value: number
  fullMark: number
}

// 生成日期序列
const generateDateRange = (startDate: Date, days: number): Date[] => {
  const dates: Date[] = []
  for (let i = 0; i < days; i++) {
    const date = new Date(startDate)
    date.setDate(startDate.getDate() + i)
    dates.push(date)
  }
  return dates
}

// 生成权益曲线数据
export const generateEquityData = (initialCapital = 100000, days = 180): EquityPoint[] => {
  const startDate = new Date('2024-01-01')
  const dates = generateDateRange(startDate, days)
  
  let currentValue = initialCapital
  const data: EquityPoint[] = []
  
  dates.forEach((date, index) => {
    // 模拟每日收益率（正态分布，均值为0.1%，标准差为1.5%）
    const dailyReturn = 0.001 + (Math.random() - 0.5) * 0.03
    currentValue *= (1 + dailyReturn)
    
    // 添加一些随机波动
    currentValue += (Math.random() - 0.5) * 500
    
    data.push({
      date: date.toISOString().split('T')[0],
      value: Math.round(currentValue)
    })
  })
  
  return data
}

// 生成回撤数据
export const generateDrawdownData = (days = 180): DrawdownPoint[] => {
  const startDate = new Date('2024-01-01')
  const dates = generateDateRange(startDate, days)
  
  const data: DrawdownPoint[] = []
  let maxEquity = 100000
  
  dates.forEach((date, index) => {
    // 模拟权益值
    const equity = 100000 + Math.sin(index * 0.1) * 20000 + Math.random() * 10000
    
    // 计算回撤
    if (equity > maxEquity) {
      maxEquity = equity
    }
    const drawdown = ((maxEquity - equity) / maxEquity) * 100
    
    data.push({
      date: date.toISOString().split('T')[0],
      drawdown: parseFloat(drawdown.toFixed(2))
    })
  })
  
  return data
}

// 生成交易数据
export const generateTradeData = (count = 50): Trade[] => {
  const symbols = ['600000', '000001', '600036', '000858', '000002', '600519']
  const sides: ('buy' | 'sell')[] = ['buy', 'sell']
  
  const trades: Trade[] = []
  const startDate = new Date('2024-01-01')
  
  for (let i = 0; i < count; i++) {
    const date = new Date(startDate)
    date.setDate(startDate.getDate() + Math.floor(i / 2))
    
    const symbol = symbols[Math.floor(Math.random() * symbols.length)]
    const side = sides[Math.floor(Math.random() * sides.length)]
    const quantity = Math.floor(Math.random() * 1000) + 100
    const price = Math.random() * 100 + 50
    const profit = (Math.random() - 0.4) * 5000
    
    trades.push({
      date: date.toISOString().split('T')[0],
      symbol,
      side,
      quantity,
      price: parseFloat(price.toFixed(2)),
      profit: parseFloat(profit.toFixed(2))
    })
  }
  
  return trades
}

// 生成绩效指标数据
export const generatePerformanceData = (): PerformanceMetric[] => {
  return [
    { metric: '夏普比率', value: 85, fullMark: 100 },
    { metric: '最大回撤', value: 65, fullMark: 100 },
    { metric: '年化收益', value: 92, fullMark: 100 },
    { metric: '胜率', value: 78, fullMark: 100 },
    { metric: '盈亏比', value: 82, fullMark: 100 },
    { metric: '信息比率', value: 70, fullMark: 100 },
  ]
}

// 生成市场概览图表数据（K线数据）
export interface OHLCData {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export const generateOHLCData = (days = 60): OHLCData[] => {
  const startDate = new Date('2024-01-01')
  const dates = generateDateRange(startDate, days)
  
  let lastClose = 100
  
  return dates.map(date => {
    const open = lastClose
    const change = (Math.random() - 0.5) * 0.04
    const close = open * (1 + change)
    const high = Math.max(open, close) * (1 + Math.random() * 0.02)
    const low = Math.min(open, close) * (1 - Math.random() * 0.02)
    const volume = Math.floor(Math.random() * 1000000) + 500000
    
    lastClose = close
    
    return {
      date: date.toISOString().split('T')[0],
      open: parseFloat(open.toFixed(2)),
      high: parseFloat(high.toFixed(2)),
      low: parseFloat(low.toFixed(2)),
      close: parseFloat(close.toFixed(2)),
      volume
    }
  })
}