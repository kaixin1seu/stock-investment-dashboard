import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

interface DrawdownPoint {
  date: string
  drawdown: number
}

interface DrawdownChartProps {
  data: DrawdownPoint[]
  height?: number
}

const DrawdownChart = ({ data, height = 200 }: DrawdownChartProps) => {
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return `${date.getMonth() + 1}/${date.getDate()}`
  }

  const formatPercent = (value: number) => {
    return `${value.toFixed(2)}%`
  }

  return (
    <div className="h-full">
      <div className="text-sm text-text-muted mb-2">回撤分析</div>
      <ResponsiveContainer width="100%" height={height}>
        <AreaChart
          data={data}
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
            tickFormatter={formatPercent}
            stroke="rgba(255,255,255,0.5)"
            fontSize={12}
          />
          <Tooltip
            formatter={(value) => [formatPercent(value as number), '回撤']}
            labelFormatter={(label) => `日期: ${label}`}
            contentStyle={{
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              borderColor: 'rgba(255,255,255,0.1)',
              borderRadius: '8px',
              color: 'white'
            }}
          />
          <Area
            type="monotone"
            dataKey="drawdown"
            stroke="#EF4444"
            fill="rgba(239, 68, 68, 0.2)"
            strokeWidth={2}
            activeDot={{ r: 6, fill: '#EF4444' }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export default DrawdownChart