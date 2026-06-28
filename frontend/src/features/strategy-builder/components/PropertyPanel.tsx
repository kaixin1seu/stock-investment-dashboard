import { Settings, Save } from 'lucide-react'
import { useStrategyFlow } from '../hooks/useStrategyFlow'

const PropertyPanel = () => {
  const { selectedNode, updateNodeData } = useStrategyFlow()

  if (!selectedNode) {
    return (
      <div className="glass-panel p-6 h-full flex items-center justify-center">
        <div className="text-center">
          <Settings className="w-12 h-12 text-text-muted mx-auto mb-4" />
          <h3 className="text-lg font-bold mb-2">未选择节点</h3>
          <p className="text-text-muted">点击画布中的节点以编辑其属性</p>
        </div>
      </div>
    )
  }

  const handleChange = (field: string, value: any) => {
    updateNodeData(selectedNode.id, { [field]: value })
  }

  return (
    <div className="glass-panel p-6 h-full">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-xl font-bold">节点属性</h3>
        <button className="flex items-center space-x-2 bg-primary-500 hover:bg-primary-600 text-white px-4 py-2 rounded-lg transition-colors">
          <Save className="w-4 h-4" />
          <span>保存</span>
        </button>
      </div>

      <div className="space-y-6">
        <div>
          <label className="block text-text-muted text-sm mb-2">节点名称</label>
          <input
            type="text"
            className="w-full glass-panel px-4 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
            value={selectedNode.data.label || ''}
            onChange={(e) => handleChange('label', e.target.value)}
          />
        </div>

        <div>
          <label className="block text-text-muted text-sm mb-2">节点类型</label>
          <div className="glass-panel px-4 py-2">
            {selectedNode.type || 'default'}
          </div>
        </div>

        <div>
          <label className="block text-text-muted text-sm mb-2">参数配置</label>
          <div className="space-y-4">
            <div>
              <label className="block text-text-muted text-sm mb-1">阈值</label>
              <input
                type="range"
                min="0"
                max="100"
                className="w-full"
                defaultValue="50"
                onChange={(e) => handleChange('threshold', e.target.value)}
              />
              <div className="flex justify-between text-xs text-text-muted mt-1">
                <span>0</span>
                <span>50</span>
                <span>100</span>
              </div>
            </div>

            <div>
              <label className="block text-text-muted text-sm mb-1">周期</label>
              <select
                className="w-full glass-panel px-4 py-2 focus:outline-none"
                defaultValue="20"
                onChange={(e) => handleChange('period', e.target.value)}
              >
                <option value="5">5日</option>
                <option value="10">10日</option>
                <option value="20">20日</option>
                <option value="30">30日</option>
              </select>
            </div>

            <div>
              <label className="block text-text-muted text-sm mb-1">启用</label>
              <label className="inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  className="sr-only peer"
                  defaultChecked
                  onChange={(e) => handleChange('enabled', e.target.checked)}
                />
                <div className="relative w-11 h-6 bg-gray-700 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-500"></div>
                <span className="ml-3 text-sm font-medium">启用此节点</span>
              </label>
            </div>
          </div>
        </div>

        <div className="pt-4 border-t border-white/10">
          <h4 className="font-semibold mb-2">节点信息</h4>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-text-muted">节点ID</span>
              <span>{selectedNode.id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-text-muted">位置</span>
              <span>
                ({Math.round(selectedNode.position.x)}, {Math.round(selectedNode.position.y)})
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default PropertyPanel