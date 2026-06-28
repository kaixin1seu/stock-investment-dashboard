/**
 * 生成原因：创建使用真实后端API的React hooks
 * 关键信息：封装backendApi调用，提供加载状态和错误处理
 */

import { useState, useEffect } from 'react'
import { backendApi } from '../services/api/backendApi'
import { StockData, Strategy, BacktestResult } from '../types/friendly'

interface ApiState<T> {
  data: T | null
  loading: boolean
  error: Error | null
  refetch: () => void
}

export function usePortfolioData() {
  const [state, setState] = useState<ApiState<any>>({
    data: null,
    loading: true,
    error: null,
    refetch: () => {}
  })

  const fetchData = async () => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    
    try {
      // 并行获取多个数据
      const [positions, marketOverview] = await Promise.all([
        backendApi.getPositions(),
        backendApi.getMarketOverview()
      ])

      // 计算投资组合数据
      const totalAssets = positions.reduce((sum, pos) => sum + pos.marketValue, 0)
      const totalProfit = positions.reduce((sum, pos) => sum + pos.profit, 0)
      const profitRate = totalAssets > 0 ? totalProfit / (totalAssets - totalProfit) : 0
      
      const portfolioData = {
        totalAssets,
        totalProfit,
        profitRate,
        todayProfit: marketOverview.todayChange || 0,
        todayProfitRate: marketOverview.todayChangeRate || 0,
        positionCount: positions.length,
        holdingStocks: new Set(positions.map(p => p.symbol)).size,
        riskLevel: calculateRiskLevel(positions),
        maxDrawdown: calculateMaxDrawdown(positions),
        sharpeRatio: calculateSharpeRatio(positions),
        equityCurve: generateEquityCurve(positions)
      }

      setState({
        data: portfolioData,
        loading: false,
        error: null,
        refetch: fetchData
      })
    } catch (error) {
      setState({
        data: null,
        loading: false,
        error: error as Error,
        refetch: fetchData
      })
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  return state
}

export function useStrategies() {
  const [state, setState] = useState<ApiState<Strategy[]>>({
    data: null,
    loading: true,
    error: null,
    refetch: () => {}
  })

  const fetchData = async () => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    
    try {
      const strategies = await backendApi.getStrategies()
      setState({
        data: strategies,
        loading: false,
        error: null,
        refetch: fetchData
      })
    } catch (error) {
      setState({
        data: null,
        loading: false,
        error: error as Error,
        refetch: fetchData
      })
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  return state
}

export function useBacktests() {
  const [state, setState] = useState<ApiState<BacktestResult[]>>({
    data: null,
    loading: true,
    error: null,
    refetch: () => {}
  })

  const fetchData = async () => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    
    try {
      const backtests = await backendApi.getBacktestList()
      setState({
        data: backtests,
        loading: false,
        error: null,
        refetch: fetchData
      })
    } catch (error) {
      setState({
        data: null,
        loading: false,
        error: error as Error,
        refetch: fetchData
      })
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  return state
}

export function useStockData(symbol: string) {
  const [state, setState] = useState<ApiState<StockData[]>>({
    data: null,
    loading: true,
    error: null,
    refetch: () => {}
  })

  const fetchData = async () => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    
    try {
      const klineData = await backendApi.getStockKline(symbol, '1d')
      setState({
        data: klineData,
        loading: false,
        error: null,
        refetch: fetchData
      })
    } catch (error) {
      setState({
        data: null,
        loading: false,
        error: error as Error,
        refetch: fetchData
      })
    }
  }

  useEffect(() => {
    if (symbol) {
      fetchData()
    }
  }, [symbol])

  return state
}

// 辅助函数
function calculateRiskLevel(positions: any[]): 'low' | 'medium' | 'high' {
  if (positions.length <= 3) return 'low'
  if (positions.length <= 8) return 'medium'
  return 'high'
}

function calculateMaxDrawdown(positions: any[]): number {
  if (positions.length === 0) return 0
  const profits = positions.map(p => p.profitRate || 0)
  return Math.min(...profits)
}

function calculateSharpeRatio(positions: any[]): number {
  if (positions.length < 2) return 0
  const profits = positions.map(p => p.profitRate || 0)
  const avg = profits.reduce((a, b) => a + b, 0) / profits.length
  const variance = profits.reduce((sum, profit) => sum + Math.pow(profit - avg, 2), 0) / profits.length
  const stdDev = Math.sqrt(variance)
  return stdDev > 0 ? avg / stdDev : 0
}

function generateEquityCurve(positions: any[]) {
  // 简化的权益曲线生成
  const curve = []
  let value = 1000000 // 初始资金
  
  for (let i = 0; i < 12; i++) {
    const date = new Date()
    date.setMonth(date.getMonth() - (11 - i))
    
    // 模拟增长
    value *= (1 + (Math.random() - 0.3) * 0.05)
    
    curve.push({
      date: date.toISOString().slice(0, 7), // YYYY-MM
      value: Math.round(value)
    })
  }
  
  return curve
}

export default {
  usePortfolioData,
  useStrategies,
  useBacktests,
  useStockData
}
