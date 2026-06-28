import { Save, Play, TestTube, Download } from 'lucide-react'
import NodePalette from '../features/strategy-builder/components/NodePalette'
import FlowCanvas from '../features/strategy-builder/components/FlowCanvas'
import PropertyPanel from '../features/strategy-builder/components/PropertyPanel'

const StrategyEditor = () => {
  return (
    <div className="space-y-6">
      {/* 顶部工具栏 */}
      <div className="glass-card p-4 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">可视化策略编辑器</h1>
          <p className="text-text-muted">通过拖拽模块构建量化投资策略</p>
        </div>
        <div className="flex items-center space-x-3">
          <button className="flex items-center space-x-2 glass-panel px-4 py-2 hover:bg-white/5 transition-colors">
            <TestTube className="w-4 h-4" />
            <span>验证策略</span>
          </button>
          <button className="flex items-center space-x-2 glass-panel px-4 py-2 hover:bg-white/5 transition-colors">
            <Play className="w-4 h-4" />
            <span>快速回测</span>
          </button>
          <button className="flex items-center space-x-2 bg-primary-500 hover:bg-primary-600 text-white px-4 py-2 rounded-lg transition-colors">
            <Save className="w-4 h-4" />
            <span>保存策略</span>
          </button>
        </div>
      </div>
      
      {/* 主编辑区域 */}
      <div className="grid grid-cols-12 gap-6 h-[calc(100vh-280px)]">
        {/* 左侧模块库 */}
        <div className="col-span-2">
          <NodePalette />
        </div>
        
        {/* 中间画布 */}
        <div className="col-span-7">
          <div className="glass-panel h-full p-2">
            <FlowCanvas />
          </div>
        </div>
        
        {/* 右侧属性面板 */}
        <div className="col-span-3">
          <PropertyPanel />
        </div>
      </div>
      
      {/* 底部状态栏 */}
      <div className="glass-card p-3 flex items-center justify-between text-sm">
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-1">
            <div className="w-2 h-2 bg-success rounded-full"></div>
            <span>编辑器就绪</span>
          </div>
          <span>当前策略：未保存的策略</span>
        </div>
        <button className="flex items-center space-x-2 text-primary-500 hover:text-primary-400 transition-colors">
          <Download className="w-4 h-4" />
          <span>导出配置</span>
        </button>
      </div>
    </div>
  )
}

export default StrategyEditor