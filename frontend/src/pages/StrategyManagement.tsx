/**
 * 策略管理页面
 * 显示策略列表、参数配置、回测结果对比
 */

import React, { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { 
  Plus, Play, Settings, BarChart3, 
  TrendingUp, ChevronRight, X
} from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts'

interface Strategy {
  id: string
  name: string
  type: 'MA' | 'MACD' | 'ML'
  status: 'active' | 'inactive' | 'backtesting'
  params: Record<string, number>
  performance: {
    totalReturn: number
    sharpeRatio: number
    maxDrawdown: number
    winRate: number
  }
}

export default function StrategyManagement() {
  const [strategies, setStrategies] = useState<Strategy[]>([
    {
      id: '1',
      name: '移动平均线策略',
      type: 'MA',
      status: 'active',
      params: {
        shortPeriod: 5,
        longPeriod: 20,
        positionSize: 100
      },
      performance: {
        totalReturn: 0.25,
        sharpeRatio: 1.5,
        maxDrawdown: -0.08,
        winRate: 0.65
      }
    },
    {
      id: '2',
      name: 'MACD策略',
      type: 'MACD',
      status: 'active',
      params: {
        fastPeriod: 12,
        slowPeriod: 26,
        signalPeriod: 9
      },
      performance: {
        totalReturn: 0.35,
        sharpeRatio: 1.8,
        maxDrawdown: -0.10,
        winRate: 0.60
      }
    },
    {
      id: '3',
      name: '机器学习策略',
      type: 'ML',
      status: 'inactive',
      params: {
        lookbackPeriod: 30,
        predictionThreshold: 0.7
      },
      performance: {
        totalReturn: 0.45,
        sharpeRatio: 2.2,
        maxDrawdown: -0.12,
        winRate: 0.70
      }
    }
  ])

  const [selectedStrategy, setSelectedStrategy] = useState<Strategy | null>(null)

  const getStatusColor = (status: Strategy['status']) => {
    switch (status) {
      case 'active': return 'bg-green-100 text-green-700'
      case 'inactive': return 'bg-gray-100 text-gray-700'
      case 'backtesting': return 'bg-yellow-100 text-yellow-700'
      default: return 'bg-gray-100 text-gray-700'
    }
  }

  const getStatusText = (status: Strategy['status']) => {
    switch (status) {
      case 'active': return '运行中'
      case 'inactive': return '已停止'
      case 'backtesting': return '回测中'
      default: return '未知'
    }
  }

  const handleRunBacktest = (strategyId: string) => {
    console.log('Running backtest for strategy:', strategyId)
  }

  const handleStartStrategy = (strategyId: string) => {
    setStrategies(strategies.map(s => 
      s.id === strategyId ? {...s, status: 'active'} : s
    ))
  }

  const handleStopStrategy = (strategyId: string) => {
    setStrategies(strategies.map(s => 
      s.id === strategyId ? {...s, status: 'inactive'} : s
    ))
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white">
      {/* 顶部导航 */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-900/80 backdrop-blur-lg border-b border-slate-700">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <BarChart3 className="w-8 h-8 text-purple-500" />
              <h1 className="text-2xl font-bold bg-gradient-to-r from-purple-400 to-pink-500 bg-clip-text text-transparent">
                策略管理
              </h1>
            </div>
            <div className="flex items-center space-x-4">
              <Button variant="ghost" className="text-slate-300 hover:text-white">
                仪表盘
              </Button>
              <Button variant="default" className="bg-gradient-to-r from-purple-600 to-pink-600">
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
        {/* 页面标题和操作按钮 */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-3xl font-bold mb-2">策略列表</h2>
            <p className="text-slate-400">管理和配置您的交易策略</p>
          </div>
          <Button className="bg-gradient-to-r from-purple-600 to-pink-600 flex items-center space-x-2">
            <Plus className="w-5 h-5" />
            <span>新建策略</span>
          </Button>
        </div>

        {/* 策略卡片列表 */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          {strategies.map((strategy) => (
            <Card 
              key={strategy.id}
              className="bg-slate-800 border-slate-700 hover:border-purple-500 transition-all duration-300"
            >
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-xl mb-2">{strategy.name}</CardTitle>
                    <div className="flex items-center space-x-2">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(strategy.status)}`}>
                        {getStatusText(strategy.status)}
                      </span>
                      <span className="text-sm text-slate-400">
                        {strategy.type === 'MA' ? '移动平均' : strategy.type === 'MACD' ? 'MACD' : '机器学习'}
                      </span>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setSelectedStrategy(strategy)}
                  >
                    <ChevronRight className="w-5 h-5" />
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {/* 绩效指标 */}
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <p className="text-sm text-slate-400 mb-1">总收益率</p>
                      <p className={`text-lg font-bold ${strategy.performance.totalReturn > 0 ? 'text-green-500' : 'text-red-500'}`}>
                        {(strategy.performance.totalReturn * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-400 mb-1">夏普比率</p>
                      <p className="text-lg font-bold text-blue-400">
                        {strategy.performance.sharpeRatio.toFixed(2)}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-400 mb-1">最大回撤</p>
                      <p className="text-lg font-bold text-red-400">
                        {(strategy.performance.maxDrawdown * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-slate-400 mb-1">胜率</p>
                      <p className="text-lg font-bold text-green-400">
                        {(strategy.performance.winRate * 100).toFixed(0)}%
                      </p>
                    </div>
                  </div>

                  {/* 操作按钮 */}
                  <div className="flex space-x-2">
                    {strategy.status === 'active' ? (
                      <Button
                        variant="outline"
                        className="flex-1 border-red-600 text-red-600 hover:bg-red-600/10"
                        onClick={() => handleStopStrategy(strategy.id)}
                      >
                        停止策略
                      </Button>
                    ) : (
                      <Button
                        variant="outline"
                        className="flex-1 border-green-600 text-green-600 hover:bg-green-600/10"
                        onClick={() => handleStartStrategy(strategy.id)}
                      >
                        启动策略
                      </Button>
                    )}
                    <Button
                      variant="outline"
                      className="flex-1"
                      onClick={() => handleRunBacktest(strategy.id)}
                    >
                      <Play className="w-4 h-4 mr-2" />
                      回测
                    </Button>
                    <Button variant="outline" size="icon">
                      <Settings className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* 策略对比 */}
        <Card className="bg-slate-800 border-slate-700">
          <CardHeader>
            <CardTitle>策略绩效对比</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={400}>
              <BarChart data={[
                {name: '移动平均', 收益率: 25, 夏普: 1.5, 回撤: -8},
                {name: 'MACD', 收益率: 35, 夏普: 1.8, 回撤: -10},
                {name: '机器学习', 收益率: 45, 夏普: 2.2, 回撤: -12}
              ]}>
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }}
                  itemStyle={{ color: '#f1f5f9' }}
                />
                <Bar dataKey="收益率" fill="#3b82f6" name="收益率(%)" />
                <Bar dataKey="夏普" fill="#8b5cf6" name="夏普比率" />
                <Bar dataKey="回撤" fill="#ef4444" name="最大回撤(%)" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* 策略详情弹窗 */}
        {selectedStrategy && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
            <Card className="bg-slate-800 border-slate-700 max-w-2xl w-full m-4">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-2xl mb-2">{selectedStrategy.name}</CardTitle>
                    <div className="flex items-center space-x-2">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(selectedStrategy.status)}`}>
                        {getStatusText(selectedStrategy.status)}
                      </span>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => setSelectedStrategy(null)}
                  >
                    <X className="w-5 h-5" />
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* 策略参数 */}
                <div>
                  <h3 className="text-lg font-semibold mb-4 flex items-center space-x-2">
                    <Settings className="w-5 h-5" />
                    <span>策略参数</span>
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    {Object.entries(selectedStrategy.params).map(([key, value]) => (
                      <div key={key}>
                        <Label className="text-slate-300">{key}</Label>
                        <Input
                          type="number"
                          value={value}
                          onChange={(e) => {
                            const newParams = {...selectedStrategy.params}
                            newParams[key as keyof typeof newParams] = parseFloat(e.target.value)
                            setStrategies(strategies.map(s => 
                              s.id === selectedStrategy.id ? {...s, params: newParams} : s
                            ))
                            setSelectedStrategy({...selectedStrategy, params: newParams})
                          }}
                          className="bg-slate-700 border-slate-600 text-white"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                {/* 绩效详情 */}
                <div>
                  <h3 className="text-lg font-semibold mb-4 flex items-center space-x-2">
                    <TrendingUp className="w-5 h-5" />
                    <span>绩效分析</span>
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 bg-slate-700/50 rounded-lg">
                      <p className="text-sm text-slate-400">总收益率</p>
                      <p className={`text-2xl font-bold ${selectedStrategy.performance.totalReturn > 0 ? 'text-green-500' : 'text-red-500'}`}>
                        {(selectedStrategy.performance.totalReturn * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div className="p-4 bg-slate-700/50 rounded-lg">
                      <p className="text-sm text-slate-400">年化收益率</p>
                      <p className="text-2xl font-bold text-blue-400">
                        {(Math.pow(1 + selectedStrategy.performance.totalReturn, 1) - 1 * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div className="p-4 bg-slate-700/50 rounded-lg">
                      <p className="text-sm text-slate-400">夏普比率</p>
                      <p className="text-2xl font-bold text-purple-400">
                        {selectedStrategy.performance.sharpeRatio.toFixed(2)}
                      </p>
                    </div>
                    <div className="p-4 bg-slate-700/50 rounded-lg">
                      <p className="text-sm text-slate-400">最大回撤</p>
                      <p className="text-2xl font-bold text-red-400">
                        {(selectedStrategy.performance.maxDrawdown * 100).toFixed(2)}%
                      </p>
                    </div>
                  </div>
                </div>

                {/* 操作按钮 */}
                <div className="flex space-x-3">
                  <Button className="flex-1 bg-gradient-to-r from-purple-600 to-pink-600">
                    保存配置
                  </Button>
                  <Button
                    variant="outline"
                    className="flex-1"
                    onClick={() => setSelectedStrategy(null)}
                  >
                    取消
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </main>
    </div>
  )
}
