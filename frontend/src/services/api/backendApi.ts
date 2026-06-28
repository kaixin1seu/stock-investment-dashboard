/**
 * 生成原因：配置真实后端API调用，替换mock数据
 * 关键信息：连接数据服务(8001)和策略服务(8002)，支持所有核心功能
 */

import axios from 'axios'
import { 
  BacktestConfig, 
  BacktestResult, 
  StrategyConfig, 
  SimulationConfig,
  Strategy,
  StockData,
  IndicatorData,
  Position
} from '../../types/friendly'

// API客户端配置
const dataService = axios.create({
  baseURL: '/api/data',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

const strategyService = axios.create({
  baseURL: '/api/strategy',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 响应拦截器
dataService.interceptors.response.use(
  response => response,
  error => {
    console.error('数据服务API调用失败:', error.message)
    return Promise.reject(error)
  }
)

strategyService.interceptors.response.use(
  response => response,
  error => {
    console.error('策略服务API调用失败:', error.message)
    return Promise.reject(error)
  }
)

export const backendApi = {
  // ==================== 股票数据相关 ====================
  
  /**
   * 获取股票基本信息
   */
  getStockInfo: async (symbol: string) => {
    try {
      const response = await dataService.get(`/stock/${symbol}`)
      return response.data
    } catch (error) {
      console.error('获取股票信息失败:', error)
      throw error
    }
  },

  /**
   * 获取股票历史K线数据
   */
  getStockKline: async (symbol: string, period: string = '1d', start_date?: string, end_date?: string) => {
    try {
      const params: any = { period }
      if (start_date) params.start_date = start_date
      if (end_date) params.end_date = end_date
      
      const response = await dataService.get(`/stock/${symbol}/kline`, { params })
      return response.data.data || []
    } catch (error) {
      console.error('获取K线数据失败:', error)
      throw error
    }
  },

  /**
   * 获取实时股票数据
   */
  getRealTimeData: async (symbols: string[]) => {
    try {
      const response = await dataService.post('/stock/realtime', { symbols })
      return response.data.data || []
    } catch (error) {
      console.error('获取实时数据失败:', error)
      throw error
    }
  },

  /**
   * 搜索股票
   */
  searchStocks: async (keyword: string) => {
    try {
      const response = await dataService.get('/stock/search', { 
        params: { keyword } 
      })
      return response.data.data || []
    } catch (error) {
      console.error('搜索股票失败:', error)
      throw error
    }
  },

  // ==================== 指标数据相关 ====================
  
  /**
   * 获取技术指标数据
   */
  getIndicators: async (symbol: string, indicators: string[], start_date?: string, end_date?: string) => {
    try {
      const params: any = { indicators: indicators.join(',') }
      if (start_date) params.start_date = start_date
      if (end_date) params.end_date = end_date
      
      const response = await dataService.get(`/indicators/${symbol}`, { params })
      return response.data.data || {}
    } catch (error) {
      console.error('获取指标数据失败:', error)
      throw error
    }
  },

  /**
   * 计算技术指标
   */
  calculateIndicator: async (symbol: string, indicator: string, params: any) => {
    try {
      const response = await dataService.post(`/indicators/${symbol}/${indicator}`, params)
      return response.data.data || []
    } catch (error) {
      console.error('计算指标失败:', error)
      throw error
    }
  },

  // ==================== 策略相关 ====================
  
  /**
   * 获取策略列表
   */
  getStrategies: async () => {
    try {
      const response = await strategyService.get('/strategies')
      return response.data.data || []
    } catch (error) {
      console.error('获取策略列表失败:', error)
      throw error
    }
  },

  /**
   * 创建新策略
   */
  createStrategy: async (config: StrategyConfig) => {
    try {
      const response = await strategyService.post('/strategies', config)
      return response.data.data
    } catch (error) {
      console.error('创建策略失败:', error)
      throw error
    }
  },

  /**
   * 更新策略
   */
  updateStrategy: async (strategyId: string, config: StrategyConfig) => {
    try {
      const response = await strategyService.put(`/strategies/${strategyId}`, config)
      return response.data.data
    } catch (error) {
      console.error('更新策略失败:', error)
      throw error
    }
  },

  /**
   * 删除策略
   */
  deleteStrategy: async (strategyId: string) => {
    try {
      const response = await strategyService.delete(`/strategies/${strategyId}`)
      return response.data.success
    } catch (error) {
      console.error('删除策略失败:', error)
      throw error
    }
  },

  /**
   * 执行回测
   */
  runBacktest: async (config: BacktestConfig) => {
    try {
      const response = await strategyService.post('/backtest/run', config)
      return response.data.data
    } catch (error) {
      console.error('执行回测失败:', error)
      throw error
    }
  },

  /**
   * 获取回测结果
   */
  getBacktestResult: async (backtestId: string) => {
    try {
      const response = await strategyService.get(`/backtest/result/${backtestId}`)
      return response.data.data
    } catch (error) {
      console.error('获取回测结果失败:', error)
      throw error
    }
  },

  /**
   * 获取回测列表
   */
  getBacktestList: async () => {
    try {
      const response = await strategyService.get('/backtest/list')
      return response.data.data || []
    } catch (error) {
      console.error('获取回测列表失败:', error)
      throw error
    }
  },

  /**
   * 删除回测记录
   */
  deleteBacktest: async (backtestId: string) => {
    try {
      const response = await strategyService.delete(`/backtest/${backtestId}`)
      return response.data.success
    } catch (error) {
      console.error('删除回测失败:', error)
      throw error
    }
  },

  /**
   * 生成交易信号
   */
  generateSignals: async (strategyId: string, symbol: string, start_date?: string, end_date?: string) => {
    try {
      const params: any = {}
      if (start_date) params.start_date = start_date
      if (end_date) params.end_date = end_date
      
      const response = await strategyService.post(`/signals/${strategyId}/${symbol}`, {}, { params })
      return response.data.data || []
    } catch (error) {
      console.error('生成信号失败:', error)
      throw error
    }
  },

  /**
   * 运行模拟交易
   */
  runSimulation: async (config: SimulationConfig) => {
    try {
      const response = await strategyService.post('/simulation/run', config)
      return response.data.data
    } catch (error) {
      console.error('运行模拟失败:', error)
      throw error
    }
  },

  /**
   * 获取持仓信息
   */
  getPositions: async () => {
    try {
      const response = await strategyService.get('/positions')
      return response.data.data || []
    } catch (error) {
      console.error('获取持仓失败:', error)
      throw error
    }
  },

  /**
   * 更新持仓
   */
  updatePosition: async (positionId: string, updates: any) => {
    try {
      const response = await strategyService.put(`/positions/${positionId}`, updates)
      return response.data.data
    } catch (error) {
      console.error('更新持仓失败:', error)
      throw error
    }
  },

  // ==================== 市场数据相关 ====================
  
  /**
   * 获取市场概况
   */
  getMarketOverview: async () => {
    try {
      const response = await dataService.get('/market/overview')
      return response.data.data || {}
    } catch (error) {
      console.error('获取市场概况失败:', error)
      throw error
    }
  },

  /**
   * 获取热门股票
   */
  getHotStocks: async () => {
    try {
      const response = await dataService.get('/market/hot')
      return response.data.data || []
    } catch (error) {
      console.error('获取热门股票失败:', error)
      throw error
    }
  },

  /**
   * 获取行业板块数据
   */
  getSectorData: async () => {
    try {
      const response = await dataService.get('/market/sectors')
      return response.data.data || []
    } catch (error) {
      console.error('获取行业板块失败:', error)
      throw error
    }
  },

  // ==================== 工具函数 ====================
  
  /**
   * 健康检查
   */
  healthCheck: async () => {
    try {
      const [dataHealth, strategyHealth] = await Promise.all([
        dataService.get('/health'),
        strategyService.get('/health')
      ])
      
      return {
        dataService: dataHealth.status === 200,
        strategyService: strategyHealth.status === 200,
        timestamp: new Date().toISOString()
      }
    } catch (error) {
      console.error('健康检查失败:', error)
      return {
        dataService: false,
        strategyService: false,
        error: error.message,
        timestamp: new Date().toISOString()
      }
    }
  }
}

export default backendApi
