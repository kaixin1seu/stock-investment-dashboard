import { PlusCircle, FolderKanban, History } from 'lucide-react'

const QuickActions = () => {
  const actions = [
    {
      title: '新建策略',
      description: '通过可视化编辑器创建新的量化投资策略',
      icon: PlusCircle,
      color: 'from-primary-500 to-secondary-500',
      href: '/strategy-editor'
    },
    {
      title: '我的策略库',
      description: '管理、编辑和分享您创建的量化策略',
      icon: FolderKanban,
      color: 'from-success to-emerald-500',
      href: '/strategy-library'
    },
    {
      title: '最近回测',
      description: '查看最近的策略回测结果和性能分析',
      icon: History,
      color: 'from-warning to-orange-500',
      href: '/backtest'
    }
  ]

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      {actions.map((action, index) => (
        <a
          key={index}
          href={action.href}
          className="glass-card p-6 hover:scale-[1.02] transition-all duration-300 group cursor-pointer"
        >
          <div className="flex items-start space-x-4">
            <div className={`w-12 h-12 bg-gradient-to-br ${action.color} rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform`}>
              <action.icon className="w-6 h-6 text-white" />
            </div>
            <div>
              <h3 className="text-xl font-bold">{action.title}</h3>
              <p className="text-text-muted mt-1">{action.description}</p>
              <div className="mt-4 text-primary-500 font-medium flex items-center space-x-1">
                <span>立即开始</span>
                <span className="group-hover:translate-x-1 transition-transform">→</span>
              </div>
            </div>
          </div>
        </a>
      ))}
    </div>
  )
}

export default QuickActions