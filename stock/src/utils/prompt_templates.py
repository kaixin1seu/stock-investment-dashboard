#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提示词模板库
集中管理系统中所有提示词，确保一致性、清晰度和引导性
"""

class PromptTemplates:
    """
    提示词模板类，包含系统中所有场景的提示词
    """
    
    # 系统状态提示词
    SYSTEM_STATUS = {
        'ready': '🟢 就绪 - 点击"启动应用"开始使用系统',
        'starting': '🔄 正在启动应用程序... 请稍候',
        'initializing': '📦 正在初始化系统依赖...',
        'server_started': '🌐 系统已启动，正在打开浏览器...',
        'running': '✅ 应用程序已成功启动！浏览器将自动打开',
        'stopping': '⏹️ 正在停止应用程序...',
        'stopped': '🟢 应用程序已停止 - 点击"启动应用"重新开始',
        'failed': '❌ 应用程序启动失败'
    }
    
    # 错误和警告提示词
    ERROR_MESSAGES = {
        'startup_failed': '抱歉，应用程序启动遇到问题:\n{error}\n\n请检查您的Python环境和依赖项，或查看日志文件获取更多信息。',
        'invalid_symbol': '无效的股票代码格式：{symbol}，必须是6位数字字符串',
        'data_acquisition_failed': '获取股票 {symbol} 数据失败: {error}',
        'api_limit_exceeded': 'API请求频率超出限制，请稍后重试',
        'insufficient_credit': 'API积分等级不足，当前: {current}, 需要: {required} (请求类型: {type})',
        'file_not_found': '找不到文件: {file_path}',
        'permission_denied': '没有权限访问文件: {file_path}',
        'network_error': '网络连接错误，请检查您的网络设置',
        'invalid_date_format': '无效的日期格式：{date}，必须是YYYY-MM-DD格式',
        'data_quality_issue': '股票 {symbol} 的数据质量较低 ({grade})，可能影响后续分析结果'
    }
    
    # 成功和完成提示词
    SUCCESS_MESSAGES = {
        'data_acquired': '✅ 成功获取股票 {symbol} 的数据，共 {count} 条记录',
        'data_processed': '✅ 成功处理股票 {symbol} 的数据',
        'model_trained': '✅ 成功训练股票 {symbol} 的模型，准确率: {accuracy:.2f}%',
        'visualization_generated': '✅ 成功生成股票 {symbol} 的可视化结果',
        'pipeline_completed': '✅ 股票 {symbol} 的完整处理流程已完成',
        'batch_processing_completed': '✅ 批量处理完成，共处理 {total} 个股票，成功 {completed} 个',
        'cache_updated': '内存缓存已更新，有效期至: {expiry}',
        'task_completed': '任务 {task_id} 已完成',
        'health_check_passed': '{source} API 健康检查通过'
    }
    
    # 确认和询问提示词
    CONFIRMATION_MESSAGES = {
        'stop_application': '确定要停止应用程序吗？\n\n停止后您可以随时重新启动。',
        'force_update_data': '确定要强制更新股票 {symbol} 的数据吗？\n\n这将覆盖现有数据并重新从API获取。',
        'delete_data': '确定要删除股票 {symbol} 的数据吗？\n\n此操作不可撤销。',
        'reset_settings': '确定要重置所有设置为默认值吗？\n\n此操作不可撤销。',
        'exit_application': '确定要退出应用程序吗？\n\n正在运行的任务将被终止。'
    }
    
    # 进度和步骤提示词
    PROGRESS_MESSAGES = {
        'step_start': '步骤 {step}: 开始{action}...',
        'step_complete': '步骤 {step}: {action} 完成',
        'data_acquisition_start': '步骤 1: 开始获取股票 {symbol} 的数据...',
        'data_acquisition_complete': '步骤 1: 股票 {symbol} 的数据获取完成',
        'data_quality_check': '步骤 1.5: 开始监控股票 {symbol} 的数据质量...',
        'data_processing_start': '步骤 2: 开始处理股票 {symbol} 的数据...',
        'data_processing_complete': '步骤 2: 股票 {symbol} 的数据处理完成',
        'model_training_start': '步骤 3: 开始训练股票 {symbol} 的模型...',
        'model_training_complete': '步骤 3: 股票 {symbol} 的模型训练完成',
        'visualization_start': '步骤 4: 开始生成股票 {symbol} 的可视化结果...',
        'visualization_complete': '步骤 4: 股票 {symbol} 的可视化生成完成',
        'batch_start': '=== 开始处理股票 {symbol} ===',
        'batch_end': '=== 股票 {symbol} 处理完成 ==='
    }
    
    # 帮助和指导提示词
    HELP_MESSAGES = {
        'setting_in_development': '🎯 设置功能开发中...\n\n即将支持：\n• API密钥管理\n• 数据源配置\n• 模型参数调整\n• 系统更新检查\n• 日志级别设置\n\n敬请期待！',
        'how_to_get_token': '💡 如何获取Tushare API Token？\n\n1. 访问 https://tushare.pro/ 注册账号\n2. 登录后在个人中心获取Token\n3. 将Token添加到.env文件中',
        'data_source_guide': '📊 数据源选择指南：\n• tushare: 高质量、全覆盖的金融数据\n• eastmoney: 稳定可靠的备用数据源\n• simulated: 用于测试的模拟数据',
        'model_selection_guide': '🤖 模型选择指南：\n• random_forest: 适合一般股票预测场景\n• lstm: 适合时间序列预测\n• xgboost: 适合高维特征数据\n• svm: 适合分类预测',
        'cache_management_guide': '💾 缓存管理提示：\n• 缓存有效期：{ttl}秒\n• 最小更新间隔：{interval}秒\n• 可通过设置强制更新数据'
    }
    
    # 批量处理报告提示词
    BATCH_REPORT = {
        'title': '=== 批量处理报告 ===',
        'summary': '总处理股票数: {total}\n成功完成: {completed}\n处理失败: {failed}',
        'quality_summary': '平均数据质量得分: {avg_score:.2f}',
        'failed_symbols_title': '\n失败的股票:',
        'failed_symbol_item': '- {symbol}: {error}',
        'end': '=== 批量处理报告结束 ==='
    }
    
    # 系统信息提示词
    SYSTEM_INFO = {
        'version': 'v{version} | 支持Python {python_version}',
        'running': '系统正在运行，按 Ctrl+C 停止...',
        'status_report': '系统状态 - 运行中: {running}, 任务统计: {task_stats}',
        'cache_stats': '当前缓存统计: 命中 {hits}/{requests} (内存使用: {memory} 字节)',
        'api_stats': 'API请求统计: 总请求 {total}, 成功 {success}, 失败 {failed}, 成功率: {success_rate:.1f}%'
    }
    
    # 数据质量提示词
    DATA_QUALITY = {
        'check_start': '开始检查数据质量...',
        'check_passed': '数据质量检查通过',
        'check_failed': '数据质量检查不通过，开始自动修复...',
        'fix_succeeded': '数据修复成功，质量检查通过',
        'fix_failed': '数据修复后质量仍不达标: {issues}',
        'report_generated': '数据质量报告生成完成，得分: {score}, 等级: {grade}'
    }
    
    # 任务和调度提示词
    TASK_MESSAGES = {
        'task_added': '已添加{task_type}任务: {task_id}，股票代码: {symbol}',
        'task_running': '任务 {task_id} 正在执行: {step}，进度: {progress:.1%}',
        'task_completed': '任务 {task_id} 已完成',
        'task_failed': '任务 {task_id} 执行失败: {error}',
        'task_timeout': '任务 {task_id} 执行超时',
        'scheduler_started': '任务调度器已启动',
        'scheduler_stopped': '任务调度器已停止'
    }
    
    @classmethod
    def get_template(cls, category, key, **kwargs):
        """
        获取指定类别的提示词模板
        
        Args:
            category: 提示词类别（如'SYSTEM_STATUS', 'ERROR_MESSAGES'）
            key: 提示词键名
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的提示词
        """
        try:
            template_dict = getattr(cls, category)
            template = template_dict[key]
            return template.format(**kwargs)
        except AttributeError:
            raise ValueError(f"未知的提示词类别: {category}")
        except KeyError:
            raise ValueError(f"未知的提示词键名: {key} in {category}")
        except KeyError as e:
            raise ValueError(f"缺少模板参数: {e}")
    
    @classmethod
    def get_system_status(cls, status, **kwargs):
        """
        获取系统状态提示词
        
        Args:
            status: 状态名称
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的系统状态提示词
        """
        return cls.get_template('SYSTEM_STATUS', status, **kwargs)
    
    @classmethod
    def get_error_message(cls, error_type, **kwargs):
        """
        获取错误提示词
        
        Args:
            error_type: 错误类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的错误提示词
        """
        return cls.get_template('ERROR_MESSAGES', error_type, **kwargs)
    
    @classmethod
    def get_success_message(cls, success_type, **kwargs):
        """
        获取成功提示词
        
        Args:
            success_type: 成功类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的成功提示词
        """
        return cls.get_template('SUCCESS_MESSAGES', success_type, **kwargs)
    
    @classmethod
    def get_confirmation_message(cls, confirmation_type, **kwargs):
        """
        获取确认提示词
        
        Args:
            confirmation_type: 确认类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的确认提示词
        """
        return cls.get_template('CONFIRMATION_MESSAGES', confirmation_type, **kwargs)
    
    @classmethod
    def get_progress_message(cls, progress_type, **kwargs):
        """
        获取进度提示词
        
        Args:
            progress_type: 进度类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的进度提示词
        """
        return cls.get_template('PROGRESS_MESSAGES', progress_type, **kwargs)
    
    @classmethod
    def get_help_message(cls, help_type, **kwargs):
        """
        获取帮助提示词
        
        Args:
            help_type: 帮助类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的帮助提示词
        """
        return cls.get_template('HELP_MESSAGES', help_type, **kwargs)
    
    @classmethod
    def get_system_info(cls, info_type, **kwargs):
        """
        获取系统信息提示词
        
        Args:
            info_type: 信息类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的系统信息提示词
        """
        return cls.get_template('SYSTEM_INFO', info_type, **kwargs)
    
    @classmethod
    def get_data_quality_message(cls, message_type, **kwargs):
        """
        获取数据质量提示词
        
        Args:
            message_type: 消息类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的数据分析提示词
        """
        return cls.get_template('DATA_QUALITY', message_type, **kwargs)
    
    @classmethod
    def get_task_message(cls, message_type, **kwargs):
        """
        获取任务相关提示词
        
        Args:
            message_type: 消息类型
            **kwargs: 模板参数
            
        Returns:
            str: 格式化后的任务提示词
        """
        return cls.get_template('TASK_MESSAGES', message_type, **kwargs)

# 创建全局实例
get_prompt = PromptTemplates
