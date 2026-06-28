/**
 * 仪表盘页面
 * 显示投资组合概览、实时盈亏、风险指标
 */

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { 
  TrendingUp, TrendingDown, 
  DollarSign, PieChart, Activity,
  AlertTriangle, CheckCircle2
} from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

interface DashboardData {
  totalAssets: number
  totalProfit: number
  profitRate: number
  todayProfit: number
  todayProfitRate: number
  positionCount: number
  holdingStocks: number
  riskLevel: 'low' | 'medium' | 'high'
  maxDrawdown: number
  sharpeRatio: number
  equityCurve: Array<{date: string, value: number}>
}

export default function Dashboard() {
  const [data, setData] = useState<DashboardData>({
    totalAssets: 1500000,
    totalProfit: 500000,
    profitRate: 0.5,
    todayProfit: 12500,
    todayProfitRate: 0.0084,
    positionCount: 8,
    holdingStocks: 5,
    riskLevel: 'medium',
    maxDrawdown: -0.12,
    sharpeRatio: 1.85,
    equityCurve: [
      {date: '2024-01', value: 1000000},
      {date: '2024-02', value: 1050000},
      {date: '2024-03', value: 1020000},
      {date: '2024-04', value: 1150000},
      {date: '2024-05', value: 1180000},
      {date: '2024-06', value: 1250000},
      {date: '2024-07', value: 1320000},
      {date: '2024-08', value: 1280000},
      {date: '2024-09', value: 1400000},
      {date: '2024-10', value: 1450000},
      {date: '2024-11', value: 1480000},
      {date: '2024-12', value: 1500000}
    ]
  })

  const riskLevelColor = {
    low: 'text-green-600',
    medium: 'text-yellow-600',
    high: 'text-red-600'
  }

  const riskLevelBg = {
    low: 'bg-green-100',
    medium: 'bg-yellow-100',
    high: 'bg-red-100'
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white">
      {/* 顶部导航 */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-900/80 backdrop-blur-lg border-b border-slate-700">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Activity className="w-8 h-8 text-blue-500" />
              <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
                股票量化投资系统
              </h1>
            </div>
            <div className="flex items-center space-x-4">
              <Button variant="ghost" className="text-slate-300 hover:text-white">
                仪表盘
              </Button>
              <Button variant="ghost" className="text-slate-300 hover:text-white">
                策略管理
              </Button>
              <Button variant="ghost" className="text-slate-300 hover:text-white">
                交易执行
              </Button>
              <Button variant="ghost" className="text-slate-300 hover:text-white">
                数据分析
              </Button>
            </div>
          </div>
        </div>
      </nav>

      {/* 主内容区域 */}
      <main className="pt-20 p-6">
        {/* 欢迎横幅 */}
        <div className="mb-8 p-6 bg-gradient-to-r from-blue-600 to-purple-600 rounded-xl shadow-lg">
          <h2 className="text-3xl font-bold mb-2">欢迎回来，投资者</h2>
          <p className="text-blue-100">今天您的投资组合表现良好，继续保持！</p>
        </div>

        {/* 核心指标卡片 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="p-6">
              <div className="flex items-center justify-between mb-4">
                <DollarSign className="w-10 h-10 text-blue-500" />
                <span className={`text-sm font-medium ${data.totalProfit > 0 ? 'text-green-500' : 'text-red-500'}`}>
                  {data.profitRate > 0 ? '+' : ''}{(data.profitRate * 100).toFixed(2)}%
                </span>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-slate-400">总资产</p>
                <p className="text-3xl font-bold">¥{data.totalAssets.toLocaleString()}</p>
                <p className="text-sm text-slate-400">
                  总盈亏: <span className={data.totalProfit > 0 ? 'text-green-500' : 'text-red-500'}>
                    ¥{data.totalProfit.toLocaleString()}
                  </span>
                </p>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="p-6">
              <div className="flex items-center justify-between mb-4">
                {data.todayProfit > 0 ? (
                  <TrendingUp className="w-10 h-10 text-green-500" />
                ) : (
                  <TrendingDown className="w-10 h-10 text-red-500" />
                )}
                <span className={`text-sm font-medium ${data.todayProfit > 0 ? 'text-green-500' : 'text-red-500'}`}>
                  {data.todayProfit > 0 ? '+' : ''}{(data.todayProfitRate * 100).toFixed(2)}%
                </span>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-slate-400">今日盈亏</p>
                <p className="text-3xl font-bold">
                  ¥{data.todayProfit.toLocaleString()}
                </p>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="p-6">
              <div className="flex items-center justify-between mb-4">
                <PieChart className="w-10 h-10 text-purple-500" />
              </div>
              <div className="space-y-1">
                <p className="text-sm text-slate-400">持仓数量</p>
                <p className="text-3xl font-bold">{data.positionCount}</p>
                <p className="text-sm text-slate-400">
                  持有股票: {data.holdingStocks}只
                </p>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="p-6">
              <div className="flex items-center justify-between mb-4">
                <AlertTriangle className="w-10 h-10 text-yellow-500" />
                <span className={`px-2 py-1 rounded text-xs font-medium ${riskLevelBg[data.riskLevel]} ${riskLevelColor[data.riskLevel]}`}>
                  {data.riskLevel === 'low' ? '低风险' : data.riskLevel === 'medium' ? '中风险' : '高风险'}
                </span>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-slate-400">风险指标</p>
                <p className="text-3xl font-bold">夏普比率</p>
                <p className="text-2xl font-bold text-blue-400">{data.sharpeRatio.toFixed(2)}</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* 权益曲线 */}
        <Card className="bg-slate-800 border-slate-700 mb-8">
          <CardHeader>
            <CardTitle>权益曲线</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={400}>
              <LineChart data={data.equityCurve}>
                <XAxis dataKey="date" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }}
                  itemStyle={{ color: '#f1f5f9' }}
                />
                <Line 
                  type="monotone" 
                  dataKey="value" 
                  stroke="#3b82f6" 
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* 系统状态 */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle>策略运行状态</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <CheckCircle2 className="w-5 h-5 text-green-500" />
                  <span>移动平均线策略</span>
                </div>
                <span className="text-sm text-green-500">运行中</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <CheckCircle2 className="w-5 h-5 text-green-500" />
                  <span>MACD策略</span>
                </div>
                <span className="text-sm text-green-500">运行中</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <CheckCircle2 className="w-5 h-5 text-green-500" />
                  <span>机器学习策略</span>
                </div>
                <span className="text-sm text-green-500">运行中</span>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle>最新交易信号</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center justify-between p-3 bg-green-900/20 border border-green-700 rounded-lg">
                <div>
                  <p className="font-medium">000001 平安银行</p>
                  <p className="text-sm text-slate-400">价格: ¥10.50</p>
                </div>
                <Button className="bg-green-600 hover:bg-green-700">
                  买入
                </Button>
              </div>
              <div className="flex items-center justify-between p-3 bg-red-900/20 border border-red-700 rounded-lg">
                <div>
                  <p className="font-medium">600036 招商银行</p>
                  <p className="text-sm text-slate-400">价格: ¥35.25</p>
                </div>
                <Button className="bg-red-600 hover:bg-red-700">
                  卖出
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  )
}
