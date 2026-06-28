const Simulation = () => {
  return (
    <div className="glass-card p-6">
      <h1 className="text-3xl font-bold mb-6">模拟交易控制台</h1>
      <p className="text-text-muted">实时监控和管理模拟交易账户</p>
      <div className="mt-8 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-panel p-6">
          <h2 className="text-xl font-bold mb-4">账户概览</h2>
          <div className="space-y-4">
            <div>
              <div className="text-text-muted text-sm">总资产</div>
              <div className="text-2xl font-bold">¥1,248,560.00</div>
            </div>
            <div>
              <div className="text-text-muted text-sm">今日盈亏</div>
              <div className="text-xl font-bold text-success">+¥12,450.00</div>
            </div>
          </div>
        </div>
        <div className="lg:col-span-2 glass-panel p-6">
          <h2 className="text-xl font-bold mb-4">持仓列表</h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="text-left text-text-muted border-b border-white/10">
                  <th className="pb-3">股票</th>
                  <th className="pb-3">持仓</th>
                  <th className="pb-3">当前价</th>
                  <th className="pb-3">市值</th>
                  <th className="pb-3">盈亏</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-white/5">
                  <td className="py-3">600000</td>
                  <td className="py-3">1,000</td>
                  <td className="py-3">¥12.45</td>
                  <td className="py-3">¥12,450.00</td>
                  <td className="py-3 text-success">+2.3%</td>
                </tr>
                <tr className="border-b border-white/5">
                  <td className="py-3">000001</td>
                  <td className="py-3">800</td>
                  <td className="py-3">¥15.78</td>
                  <td className="py-3">¥12,624.00</td>
                  <td className="py-3 text-success">+1.8%</td>
                </tr>
                <tr>
                  <td className="py-3">600036</td>
                  <td className="py-3">500</td>
                  <td className="py-3">¥32.12</td>
                  <td className="py-3">¥16,060.00</td>
                  <td className="py-3 text-danger">-0.5%</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Simulation