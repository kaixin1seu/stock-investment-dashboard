import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

interface EquityPoint {
  date: string
  value: number
}

interface EquityCurveChartProps {
  data: EquityPoint[]
  height?: number
}

const EquityCurveChart = ({ data, height = 300 }: EquityCurveChartProps) => {
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return `${date.getMonth() + 1}/${date.getDate()}`
  }

  const formatCurrency = (value: number) => {
    return `¥${value.toLocaleString()}`
  }

  return (
    <div className="h-full">
      <div className="text-sm text-text-muted mb-2">权益曲线</div>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart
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
            tickFormatter={formatCurrency}
            stroke="rgba(255,255,255,0.5)"
            fontSize={12}
          />
          <Tooltip
            formatter={(value) => [formatCurrency(value as number), '权益']}
            labelFormatter={(label) => `日期: ${label}`}
            contentStyle={{
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              borderColor: 'rgba(255,255,255,0.1)',
              borderRadius: '8px',
              color: 'white'
            }}
          />
          <Legend />
          <Line
            type="monotone"
            dataKey="value"
            stroke="#3B82F6"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 6, fill: '#3B82F6' }}
            name="权益"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export default EquityCurveChart