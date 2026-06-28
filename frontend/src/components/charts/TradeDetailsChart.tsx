import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'

interface Trade {
  date: string
  symbol: string
  side: 'buy' | 'sell'
  quantity: number
  price: number
  profit?: number
}

interface TradeDetailsChartProps {
  trades: Trade[]
  height?: number
}

const TradeDetailsChart = ({ trades, height = 250 }: TradeDetailsChartProps) => {
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return `${date.getMonth() + 1}/${date.getDate()}`
  }

  const formatCurrency = (value: number) => {
    return `¥${value.toLocaleString()}`
  }

  // 准备数据：按日期分组，计算每日盈亏
  const dailyData = trades.reduce((acc, trade) => {
    const date = trade.date
    if (!acc[date]) {
      acc[date] = { date, profit: 0, buyCount: 0, sellCount: 0 }
    }
    if (trade.profit) {
      acc[date].profit += trade.profit
    }
    if (trade.side === 'buy') {
      acc[date].buyCount += 1
    } else {
      acc[date].sellCount += 1
    }
    return acc
  }, {} as Record<string, { date: string; profit: number; buyCount: number; sellCount: number }>)

  const chartData = Object.values(dailyData)

  return (
    <div className="h-full">
      <div className="text-sm text-text-muted mb-2">交易详情</div>
      <ResponsiveContainer width="100%" height={height}>
        <BarChart
          data={chartData}
          margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
          <XAxis
            dataKey="date"
            tickFormatter={formatDate}
            stroke="rgba(255,255,255,0.5)"
            fontSize={12}
          />
          <YAxis
            stroke="rgba(255,255,255,0.5)"
            fontSize={12}
            tickFormatter={formatCurrency}
          />
          <Tooltip
            formatter={(value, name) => {
              if (name === 'profit') return [formatCurrency(value as number), '盈亏']
              return [value, name]
            }}
            labelFormatter={(label) => `日期: ${label}`}
            contentStyle={{
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              borderColor: 'rgba(255,255,255,0.1)',
              borderRadius: '8px',
              color: 'white'
            }}
          />
          <Bar
            dataKey="profit"
            name="盈亏"
            radius={[4, 4, 0, 0]}
          >
            {chartData.map((entry, index) => (
              <Cell
                key={`cell-${index}`}
                fill={entry.profit >= 0 ? '#10B981' : '#EF4444'}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export default TradeDetailsChart