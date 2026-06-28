import { Bell, Search, User } from 'lucide-react'

const Navigation = () => {
  return (
    <nav className="glass-panel fixed top-0 left-0 right-0 z-50 px-6 py-4 flex items-center justify-between">
      <div className="flex items-center space-x-8">
        <div className="flex items-center space-x-2">
          <div className="w-8 h-8 bg-gradient-to-br from-primary-500 to-secondary-500 rounded-lg"></div>
          <span className="text-xl font-bold">QuantVision</span>
        </div>
        
        <div className="hidden md:flex items-center space-x-6">
          <a href="/" className="hover:text-primary-500 transition-colors">仪表盘</a>
          <a href="/strategy-editor" className="hover:text-primary-500 transition-colors">策略编辑器</a>
          <a href="/backtest" className="hover:text-primary-500 transition-colors">回测</a>
          <a href="/simulation" className="hover:text-primary-500 transition-colors">模拟交易</a>
        </div>
      </div>
      
      <div className="flex items-center space-x-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-text-muted w-4 h-4" />
          <input
            type="text"
            placeholder="搜索股票、策略..."
            className="glass-card pl-10 pr-4 py-2 w-64 focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
        </div>
        
        <button className="glass-card p-2 hover:bg-white/5 transition-colors">
          <Bell className="w-5 h-5" />
        </button>
        
        <button className="glass-card p-2 hover:bg-white/5 transition-colors">
          <User className="w-5 h-5" />
        </button>
      </div>
    </nav>
  )
}

export default Navigation