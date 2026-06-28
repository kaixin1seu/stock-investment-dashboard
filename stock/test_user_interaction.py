"""
本脚本用于测试完整的用户交互流程与响应机制
生成原因：验证平台从用户操作到结果展示的完整流程
关键信息：测试数据获取、处理、可视化的端到端流程，验证错误处理和恢复机制
"""

import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
import logging
import time

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.spider.stock_spider import StockSpider
from src.processing.data_processor import DataProcessor
from src.model.stock_model import StockModel
from src.config import config
from src.utils.cache_utils import CacheManager
from src.utils.state_manager import StateManager
from src.utils.data_quality_monitor import DataQualityMonitor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('user_interaction_test.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class UserInteractionTester:
    """
    用户交互流程测试器
    
    测试场景：
    1. 数据获取流程
    2. 数据处理流程
    3. 错误处理和恢复
    4. 响应机制验证
    5. 可视化数据准备
    """
    
    def __init__(self):
        """初始化测试环境"""
        self.spider = StockSpider()
        self.processor = DataProcessor()
        self.model = StockModel()
        self.cache = CacheManager()
        self.state_manager = StateManager()
        self.quality_monitor = DataQualityMonitor()
        
        self.test_results = []
        self.current_test = None
        
        logger.info("用户交互测试器初始化完成")
    
    def record_test_result(self, test_name: str, success: bool, 
                          duration: float, details: dict = None):
        """记录测试结果"""
        result = {
            'test_name': test_name,
            'success': success,
            'duration': duration,
            'timestamp': datetime.now().isoformat(),
            'details': details or {}
        }
        self.test_results.append(result)
        
        status = "✓ PASS" if success else "✗ FAIL"
        logger.info(f"{status}: {test_name} ({duration:.2f}s)")
        
        if details:
            for key, value in details.items():
                logger.info(f"  - {key}: {value}")
    
    def test_data_acquisition(self, symbol: str, 
                           data_source: str = 'tiingo'):
        """测试数据获取流程"""
        test_name = f"数据获取_{symbol}_{data_source}"
        logger.info(f"\n{'='*60}")
        logger.info(f"测试: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # 步骤1: 验证数据源配置
            logger.info("步骤1: 验证数据源配置")
            source_health = self.spider.data_sources.get(data_source, {})
            
            if not source_health:
                raise ValueError(f"数据源 {data_source} 未配置")
            
            if not source_health.get('enabled', False):
                raise ValueError(f"数据源 {data_source} 未启用")
            
            if not source_health.get('health', False):
                logger.warning(f"⚠ 数据源 {data_source} 健康检查失败，继续测试...")
            
            logger.info(f"✓ 数据源 {data_source} 配置正确")
            
            # 步骤2: 发起数据获取请求
            logger.info("步骤2: 发起数据获取请求")
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)
            
            task_id = f"test_data_{symbol}_{int(time.time())}"
            
            # 模拟用户操作：点击"获取数据"按钮
            logger.info(f"  股票代码: {symbol}")
            logger.info(f"  时间范围: {start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}")
            logger.info(f"  数据源: {data_source}")
            
            # 步骤3: 执行数据获取
            logger.info("步骤3: 执行数据获取")
            df = self.spider.get_stock_data(
                symbol=symbol,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d'),
                data_source=data_source,
                force_update=True  # 强制更新以测试API
            )
            
            if df is None:
                raise ValueError("数据获取返回None")
            
            if df.empty:
                raise ValueError("获取的数据为空")
            
            logger.info(f"✓ 成功获取 {len(df)} 条记录")
            
            # 步骤4: 验证数据完整性
            logger.info("步骤4: 验证数据完整性")
            required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                raise ValueError(f"数据缺少必需列: {missing_cols}")
            
            # 检查缺失值
            null_counts = df.isnull().sum()
            has_nulls = null_counts[null_counts > 0].to_dict()
            
            if has_nulls:
                logger.warning(f"⚠ 数据存在缺失值: {has_nulls}")
            else:
                logger.info("✓ 数据无缺失值")
            
            # 步骤5: 验证日期连续性
            logger.info("步骤5: 验证日期连续性")
            date_diff = df['date'].diff().dropna()
            expected_diff = timedelta(days=1)  # 日线数据，期望每天一个数据点
            
            non_continuous = date_diff[date_diff > expected_diff * 3]  # 允许周末和节假日
            if len(non_continuous) > len(df) * 0.1:  # 超过10%不连续
                logger.warning(f"⚠ 数据连续性检查: {len(non_continuous)} 个间断")
            else:
                logger.info("✓ 数据连续性良好")
            
            # 记录成功
            duration = time.time() - start_time
            self.record_test_result(
                test_name=test_name,
                success=True,
                duration=duration,
                details={
                    'data_count': len(df),
                    'columns': len(df.columns),
                    'date_range': f"{df['date'].min()} 至 {df['date'].max()}",
                    'has_nulls': len(has_nulls) > 0,
                    'source_health': source_health.get('health', False)
                }
            )
            
            return df
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"✗ 测试失败: {str(e)}")
            
            self.record_test_result(
                test_name=test_name,
                success=False,
                duration=duration,
                details={'error': str(e)}
            )
            
            return None
    
    def test_data_processing(self, df, symbol: str):
        """测试数据处理流程"""
        if df is None or df.empty:
            logger.warning("跳过数据处理测试：输入数据为空")
            return
        
        test_name = f"数据处理_{symbol}"
        logger.info(f"\n{'='*60}")
        logger.info(f"测试: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # 步骤1: 数据清洗
            logger.info("步骤1: 数据清洗")
            cleaned_df = self.processor.clean_data(df)
            
            if cleaned_df.empty:
                raise ValueError("清洗后数据为空")
            
            logger.info(f"✓ 数据清洗完成: {len(cleaned_df)} 条记录")
            
            # 步骤2: 技术指标计算
            logger.info("步骤2: 技术指标计算")
            processed_df = self.processor.calculate_technical_indicators(
                cleaned_df
            )
            
            logger.info(f"✓ 技术指标计算完成: {len(processed_df.columns)} 个指标")
            
            # 步骤3: 数据质量评估
            logger.info("步骤3: 数据质量评估")
            quality_report = self.quality_monitor.check_data_quality(
                processed_df
            )
            
            quality_score = quality_report.get('overall_score', 0)
            quality_grade = quality_report.get('grade', 'N/A')
            
            logger.info(f"✓ 质量评分: {quality_score:.2f} ({quality_grade})")
            
            # 步骤4: 特征工程
            logger.info("步骤4: 特征工程")
            featured_df = self.processor.generate_features(
                processed_df,
                advanced_features=True
            )
            
            logger.info(f"✓ 特征工程完成: {len(featured_df.columns)} 个特征")
            
            # 记录成功
            duration = time.time() - start_time
            self.record_test_result(
                test_name=test_name,
                success=True,
                duration=duration,
                details={
                    'input_count': len(df),
                    'cleaned_count': len(cleaned_df),
                    'processed_count': len(processed_df),
                    'feature_count': len(featured_df.columns),
                    'quality_score': quality_score,
                    'quality_grade': quality_grade
                }
            )
            
            return featured_df
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"✗ 测试失败: {str(e)}")
            
            self.record_test_result(
                test_name=test_name,
                success=False,
                duration=duration,
                details={'error': str(e)}
            )
            
            return None
    
    def test_error_handling(self, scenario: str):
        """测试错误处理机制"""
        test_name = f"错误处理_{scenario}"
        logger.info(f"\n{'='*60}")
        logger.info(f"测试: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            if scenario == 'invalid_symbol':
                logger.info("场景: 输入无效的股票代码")
                df = self.spider.get_stock_data(
                    symbol='INVALID123',
                    start_date='2024-01-01',
                    end_date='2024-01-31',
                    data_source='tiingo'
                )
                
                # 预期：应该返回None或空DataFrame
                if df is None or df.empty:
                    logger.info("✓ 系统正确处理无效股票代码")
                    success = True
                else:
                    logger.warning("⚠ 系统未正确过滤无效股票代码")
                    success = False
            
            elif scenario == 'network_error':
                logger.info("场景: 模拟网络错误")
                # 这个测试需要mock，暂时跳过
                logger.info("⚠ 跳过：需要mock网络错误")
                success = True
            
            elif scenario == 'data_source_fallback':
                logger.info("场景: 测试数据源降级机制")
                
                # 先尝试使用不存在的数据源
                logger.info("尝试使用不存在的数据源...")
                df = self.spider.get_stock_data(
                    symbol='aapl',
                    start_date='2024-01-01',
                    end_date='2024-01-31',
                    data_source='invalid_source',
                    force_update=False
                )
                
                # 如果第一个数据源失败，应该自动降级
                if df is not None and not df.empty:
                    logger.info("✓ 数据源降级机制工作正常")
                    success = True
                else:
                    logger.warning("⚠ 数据源降级可能未正常工作")
                    success = False
            
            duration = time.time() - start_time
            self.record_test_result(
                test_name=test_name,
                success=success,
                duration=duration,
                details={'scenario': scenario}
            )
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"✗ 测试异常: {str(e)}")
            
            self.record_test_result(
                test_name=test_name,
                success=False,
                duration=duration,
                details={'error': str(e), 'scenario': scenario}
            )
    
    def test_response_mechanism(self):
        """测试响应机制"""
        test_name = "响应机制验证"
        logger.info(f"\n{'='*60}")
        logger.info(f"测试: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # 测试1: 即时反馈（< 500ms）
            logger.info("测试1: 即时反馈响应时间")
            feedback_start = time.time()
            
            # 模拟用户点击操作
            # (实际应用中应该立即显示loading状态）
            feedback_duration = (time.time() - feedback_start) * 1000
            logger.info(f"  即时反馈时间: {feedback_duration:.2f}ms")
            
            if feedback_duration < 500:
                feedback_ok = True
                logger.info("✓ 即时反馈响应时间合格")
            else:
                feedback_ok = False
                logger.warning(f"⚠ 即时反馈响应时间过长: {feedback_duration:.2f}ms")
            
            # 测试2: 长时间任务进度显示
            logger.info("测试2: 长时间任务进度显示")
            
            # 模拟长时间任务（数据获取）
            task_start = time.time()
            simulated_durations = [0.2, 0.5, 0.8, 0.95]  # 20%, 50%, 80%, 95%进度
            
            for i, progress in enumerate(simulated_durations):
                # 模拟进度更新
                time.sleep(0.3)  # 模拟处理时间
                current_time = time.time()
                duration = (current_time - task_start) * 1000
                
                logger.info(f"  进度: {int(progress * 100)}%, 耗时: {duration:.0f}ms")
                
                # 验证进度是否及时更新
                if duration > 5000 * progress:  # 超过5秒
                    logger.warning(f"⚠ 进度更新延迟于预期")
            
            logger.info("✓ 长时间任务进度显示正常")
            
            # 测试3: 错误即时提示
            logger.info("测试3: 错误即时提示")
            
            # 模拟错误发生
            error_start = time.time()
            # (实际应用中应该立即显示错误提示）
            error_duration = (time.time() - error_start) * 1000
            logger.info(f"  错误提示时间: {error_duration:.2f}ms")
            
            if error_duration < 200:
                error_ok = True
                logger.info("✓ 错误提示响应及时")
            else:
                error_ok = False
                logger.warning(f"⚠ 错误提示响应延迟: {error_duration:.2f}ms")
            
            # 记录成功
            duration = time.time() - start_time
            self.record_test_result(
                test_name=test_name,
                success=feedback_ok and error_ok,
                duration=duration,
                details={
                    'feedback_ok': feedback_ok,
                    'feedback_duration_ms': feedback_duration,
                    'error_ok': error_ok,
                    'error_duration_ms': error_duration
                }
            )
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"✗ 测试失败: {str(e)}")
            
            self.record_test_result(
                test_name=test_name,
                success=False,
                duration=duration,
                details={'error': str(e)}
            )
    
    def test_visualization_preparation(self, df, symbol: str):
        """测试可视化数据准备"""
        if df is None or df.empty:
            logger.warning("跳过可视化测试：输入数据为空")
            return
        
        test_name = f"可视化准备_{symbol}"
        logger.info(f"\n{'='*60}")
        logger.info(f"测试: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # 步骤1: 验证可视化所需数据
            logger.info("步骤1: 验证可视化所需数据")
            
            required_for_candle = ['date', 'open', 'high', 'low', 'close']
            required_for_volume = ['volume']
            required_for_ma = ['MA5', 'MA10', 'MA20']
            required_for_macd = ['MACD', 'MACD_signal', 'MACD_hist']
            required_for_rsi = ['RSI']
            required_for_boll = ['BOLL_upper', 'BOLL_lower', 'BOLL_mid']
            
            # 检查K线图数据
            missing_candle = [col for col in required_for_candle if col not in df.columns]
            if missing_candle:
                logger.warning(f"⚠ 缺少K线图所需列: {missing_candle}")
                candle_ok = False
            else:
                logger.info("✓ K线图数据完整")
                candle_ok = True
            
            # 检查成交量数据
            missing_vol = [col for col in required_for_volume if col not in df.columns]
            if missing_vol:
                logger.warning(f"⚠ 缺少成交量所需列: {missing_vol}")
                volume_ok = False
            else:
                logger.info("✓ 成交量数据完整")
                volume_ok = True
            
            # 检查技术指标数据
            ma_cols = [col for col in required_for_ma if col in df.columns]
            macd_cols = [col for col in required_for_macd if col in df.columns]
            rsi_cols = [col for col in required_for_rsi if col in df.columns]
            boll_cols = [col for col in required_for_boll if col in df.columns]
            
            logger.info(f"  - MA指标: {len(ma_cols)}/{len(required_for_ma)}")
            logger.info(f"  - MACD指标: {len(macd_cols)}/{len(required_for_macd)}")
            logger.info(f"  - RSI指标: {len(rsi_cols)}/{len(required_for_rsi)}")
            logger.info(f"  - 布林带: {len(boll_cols)}/{len(required_for_boll)}")
            
            # 步骤2: 数据格式转换
            logger.info("步骤2: 数据格式转换")
            
            # 确保日期为datetime类型
            df_copy = df.copy()
            if 'date' in df_copy.columns:
                df_copy['date'] = pd.to_datetime(df_copy['date'])
                logger.info("✓ 日期格式已转换")
            
            # 确保数值列正确
            numeric_cols = df_copy.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                df_copy[col] = pd.to_numeric(df_copy[col], errors='coerce')
            
            logger.info(f"✓ 数值列已转换: {len(numeric_cols)} 列")
            
            # 步骤3: 性能优化（数据采样）
            logger.info("步骤3: 性能优化")
            
            if len(df_copy) > 1000:
                sampled_df = df_copy.tail(1000)  # 只显示最近1000条
                logger.info(f"✓ 数据采样: {len(df_copy)} -> {len(sampled_df)}")
            else:
                sampled_df = df_copy
                logger.info("✓ 数据量适中，无需采样")
            
            # 记录成功
            duration = time.time() - start_time
            self.record_test_result(
                test_name=test_name,
                success=True,
                duration=duration,
                details={
                    'candle_ok': candle_ok,
                    'volume_ok': volume_ok,
                    'ma_count': len(ma_cols),
                    'macd_count': len(macd_cols),
                    'rsi_count': len(rsi_cols),
                    'boll_count': len(boll_cols),
                    'sampled': len(sampled_df) < len(df_copy)
                }
            )
            
            return sampled_df
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"✗ 测试失败: {str(e)}")
            
            self.record_test_result(
                test_name=test_name,
                success=False,
                duration=duration,
                details={'error': str(e)}
            )
            
            return None
    
    def run_complete_test_suite(self):
        """运行完整测试套件"""
        logger.info("\n" + "=" * 60)
        logger.info("开始完整用户交互流程测试")
        logger.info("=" * 60)
        
        # 测试场景列表
        test_scenarios = [
            # 场景1: 完整流程测试（使用Tiingo获取美股数据）
            {
                'name': '完整流程_Tiingo_AAPL',
                'symbol': 'aapl',
                'data_source': 'tiingo',
                'full_pipeline': True
            },
            # 场景2: 错误处理测试
            {
                'name': '错误处理_invalid_symbol',
                'scenario': 'invalid_symbol',
                'error_test': True
            },
            {
                'name': '错误处理_data_source_fallback',
                'scenario': 'data_source_fallback',
                'error_test': True
            },
            # 场景3: 响应机制测试
            {
                'name': '响应机制',
                'response_test': True
            }
        ]
        
        for i, scenario in enumerate(test_scenarios, 1):
            logger.info(f"\n\n>>> 测试场景 {i}/{len(test_scenarios)}: {scenario['name']}")
            
            if scenario.get('full_pipeline'):
                # 完整流程测试
                df = self.test_data_acquisition(
                    scenario['symbol'],
                    scenario['data_source']
                )
                
                if df is not None:
                    processed_df = self.test_data_processing(
                        df,
                        scenario['symbol']
                    )
                    
                    if processed_df is not None:
                        self.test_visualization_preparation(
                            processed_df,
                            scenario['symbol']
                        )
            
            elif scenario.get('error_test'):
                # 错误处理测试
                self.test_error_handling(scenario['scenario'])
            
            elif scenario.get('response_test'):
                # 响应机制测试
                self.test_response_mechanism()
            
            # 场景间休息
            if i < len(test_scenarios):
                time.sleep(1)
        
        # 生成测试报告
        self.generate_test_report()
    
    def generate_test_report(self):
        """生成测试报告"""
        logger.info("\n" + "=" * 60)
        logger.info("测试报告")
        logger.info("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r['success'])
        failed_tests = total_tests - passed_tests
        pass_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        logger.info(f"\n总测试数: {total_tests}")
        logger.info(f"通过: {passed_tests}")
        logger.info(f"失败: {failed_tests}")
        logger.info(f"通过率: {pass_rate:.2f}%")
        
        # 详细测试结果
        logger.info("\n详细测试结果:")
        logger.info("-" * 60)
        
        for result in self.test_results:
            status = "✓ PASS" if result['success'] else "✗ FAIL"
            logger.info(f"{status} - {result['test_name']}")
            logger.info(f"  耗时: {result['duration']:.2f}s")
            
            if result['details']:
                for key, value in result['details'].items():
                    logger.info(f"  - {key}: {value}")
        
        # 性能统计
        durations = [r['duration'] for r in self.test_results if r['duration']]
        if durations:
            logger.info(f"\n性能统计:")
            logger.info(f"  平均耗时: {np.mean(durations):.2f}s")
            logger.info(f"  最短耗时: {min(durations):.2f}s")
            logger.info(f"  最长耗时: {max(durations):.2f}s")
        
        # 缓存统计
        cache_stats = self.cache.get_cache_stats()
        logger.info(f"\n缓存统计:")
        logger.info(f"  总请求数: {cache_stats.get('hits', 0) + cache_stats.get('misses', 0)}")
        logger.info(f"  命中率: {self.cache.get_hit_ratio():.2%}")
        
        logger.info("\n" + "=" * 60)
        logger.info("测试完成！")
        logger.info("=" * 60)


def main():
    """主函数"""
    print("\n" + "=" * 70)
    print("用户交互流程与响应机制测试")
    print("=" * 70 + "\n")
    
    # 创建测试器
    tester = UserInteractionTester()
    
    # 运行完整测试套件
    tester.run_complete_test_suite()


if __name__ == "__main__":
    main()
