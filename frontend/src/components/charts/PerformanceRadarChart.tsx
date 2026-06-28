import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ResponsiveContainer } from 'recharts'

interface PerformanceMetric {
  metric: string
  value: number
  fullMark: number
}

interface PerformanceRadarChartProps {
  data: PerformanceMetric[]
  height?: number
}

const PerformanceRadarChart = ({ data, height = 250 }: PerformanceRadarChartProps) => {
  return (
    <div className="h-full">
      <div className="text-sm text-text-muted mb-2">绩效指标雷达图</div>
      <ResponsiveContainer width="100%" height={height}>
        <RadarChart data={data}>
          <PolarGrid stroke="rgba(255,255,255,0.2)" />
          <PolarAngleAxis dataKey="metric" stroke="rgba(255,255,255,0.5)" fontSize={12} />
          <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="rgba(255,255,255,0.5)" fontSize={10} />
          <Radar
            name="绩效"
            dataKey="value"
            stroke="#8B5CF6"
            fill="rgba(139, 92, 246, 0.4)"
            fillOpacity={0.6}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}

export default PerformanceRadarChart