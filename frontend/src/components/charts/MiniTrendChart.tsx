import { LineChart, Line, ResponsiveContainer } from 'recharts'

interface MiniTrendChartProps {
  data: number[]
  positive?: boolean
  height?: number
}

const MiniTrendChart = ({ data, positive = true, height = 40 }: MiniTrendChartProps) => {
  const chartData = data.map((value, index) => ({ index, value }))
  
  return (
    <div className="w-full" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 2, right: 2, bottom: 2, left: 2 }}>
          <Line
            type="monotone"
            dataKey="value"
            stroke={positive ? '#10B981' : '#EF4444'}
            strokeWidth={1.5}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export default MiniTrendChart