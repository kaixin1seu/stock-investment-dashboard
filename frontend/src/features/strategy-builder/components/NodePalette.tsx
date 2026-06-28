import { TrendingUp, Filter, Calculator, Target, BarChart3, Shield } from 'lucide-react'

const nodeTypes = [
  { type: 'indicator', label: '技术指标', icon: TrendingUp, color: 'from-blue-500 to-cyan-500' },
  { type: 'condition', label: '条件判断', icon: Filter, color: 'from-purple-500 to-pink-500' },
  { type: 'signal', label: '买卖信号', icon: Target, color: 'from-green-500 to-emerald-500' },
  { type: 'calculator', label: '计算器', icon: Calculator, color: 'from-yellow-500 to-orange-500' },
  { type: 'chart', label: '图表', icon: BarChart3, color: 'from-red-500 to-rose-500' },
  { type: 'risk', label: '风控', icon: Shield, color: 'from-gray-500 to-slate-500' },
]

const NodePalette = () => {
  const onDragStart = (event: React.DragEvent, nodeType: string) => {
    event.dataTransfer.setData('application/reactflow', nodeType)
    event.dataTransfer.effectAllowed = 'move'
  }

  return (
    <div className="glass-panel p-4 h-full">
      <h3 className="text-lg font-bold mb-4">策略模块库</h3>
      <div className="space-y-3">
        {nodeTypes.map((node) => (
          <div
            key={node.type}
            className="flex items-center space-x-3 p-3 rounded-lg bg-white/5 hover:bg-white/10 transition-colors cursor-move"
            draggable
            onDragStart={(e) => onDragStart(e, node.type)}
          >
            <div className={`w-10 h-10 bg-gradient-to-br ${node.color} rounded-lg flex items-center justify-center`}>
              <node.icon className="w-5 h-5 text-white" />
            </div>
            <span className="font-medium">{node.label}</span>
          </div>
        ))}
      </div>
      
      <div className="mt-8">
        <h4 className="font-semibold mb-2">如何使用</h4>
        <ul className="space-y-1 text-sm text-text-muted">
          <li>1. 拖拽模块到右侧画布</li>
          <li>2. 连接模块创建策略逻辑</li>
          <li>3. 点击模块配置参数</li>
          <li>4. 点击验证按钮测试策略</li>
        </ul>
      </div>
    </div>
  )
}

export default NodePalette