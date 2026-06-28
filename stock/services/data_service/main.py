"""
生成原因：重构数据层，创建统一的行情数据获取与缓存服务
关键信息：FastAPI、多数据源适配、三级缓存、数据质量监控
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime, timedelta
from typing import Optional, List
import logging

# 导入配置
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent.absolute()))

from src.config import config
from src.utils.logger import setup_logger

# 初始化日志
logger = setup_logger(
    name='data_service',
    log_file=str(config.BASE_DIR / 'logs' / 'data_service.log'),
    level=logging.INFO
)

# 创建FastAPI应用
app = FastAPI(
    title="数据服务 API",
    description="股票量化投资系统 - 统一数据服务接口",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器"""
    logger.error(f"未捕获的异常: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": "服务器内部错误",
            "data": None,
            "timestamp": datetime.now().timestamp()
        }
    )

# 健康检查
@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {
        "code": 200,
        "message": "数据服务运行正常",
        "data": {
            "service": "data_service",
            "status": "healthy",
            "timestamp": datetime.now().isoformat()
        },
        "timestamp": datetime.now().timestamp()
    }

# 导入路由
from routers import stock, indicators, market

# 注册路由
app.include_router(stock.router)
app.include_router(indicators.router)
app.include_router(market.router)

# 启动事件
@app.on_event("startup")
async def startup_event():
    """服务启动时执行"""
    logger.info("数据服务启动中...")
    logger.info(f"数据目录: {config.DATA_DIR}")
    logger.info(f"缓存目录: {config.BASE_DIR / '.cache'}")
    
    # 初始化数据源
    from services.spider_service import spider_service, TushareDataSource, TiingoDataSource, SimulatedDataSource
    
    # 注册Tushare数据源
    if config.TUSHARE_TOKEN:
        spider_service.register_source(TushareDataSource(config.TUSHARE_TOKEN))
        logger.info("Tushare数据源已注册")
    
    # 注册Tiingo数据源
    if config.TIINGO_API_KEY:
        spider_service.register_source(TiingoDataSource(config.TIINGO_API_KEY))
        logger.info("Tiingo数据源已注册")
    
    # 注册模拟数据源（备用）
    spider_service.register_source(SimulatedDataSource())
    logger.info("模拟数据源已注册")
    
    # 健康检查
    logger.info("执行数据源健康检查...")
    health_results = spider_service.health_check_all()
    for source_name, is_healthy in health_results.items():
        logger.info(f"数据源 {source_name}: {'健康' if is_healthy else '不健康'}")

# 关闭事件
@app.on_event("shutdown")
async def shutdown_event():
    """服务关闭时执行"""
    logger.info("数据服务关闭中...")

if __name__ == "__main__":
    import uvicorn
    import os
    
    # 环境配置
    host = os.getenv("DATA_SERVICE_HOST", "localhost")
    port = int(os.getenv("DATA_SERVICE_PORT", "8001"))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    log_level = os.getenv("LOG_LEVEL", "info")
    
    print(f"=" * 60)
    print(f"数据服务启动中...")
    print(f"服务地址: http://{host}:{port}")
    print(f"API文档: http://{host}:{port}/docs")
    print(f"日志级别: {log_level}")
    print(f"调试模式: {'是' if debug else '否'}")
    print(f"=" * 60)
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level=log_level,
        reload=debug,
        workers=1 if debug else 2
    )
