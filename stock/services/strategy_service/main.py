"""
生成原因：重构策略引擎，创建策略服务
关键信息：FastAPI、策略管理、回测引擎、信号生成
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import Dict, Any
import logging

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent.absolute()))

from src.config import config
from src.utils.logger import setup_logger

logger = setup_logger(
    name='strategy_service',
    log_file=str(config.BASE_DIR / 'logs' / 'strategy_service.log'),
    level=logging.INFO
)

app = FastAPI(
    title="策略服务 API",
    description="股票量化投资系统 - 策略管理与回测接口",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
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

@app.get("/health")
async def health_check():
    return {
        "code": 200,
        "message": "策略服务运行正常",
        "data": {
            "service": "strategy_service",
            "status": "healthy",
            "timestamp": datetime.now().isoformat()
        },
        "timestamp": datetime.now().timestamp()
    }

@app.on_event("startup")
async def startup_event():
    logger.info("策略服务启动中...")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("策略服务关闭中...")

if __name__ == "__main__":
    import uvicorn
    import os
    
    # 环境配置
    host = os.getenv("STRATEGY_SERVICE_HOST", "localhost")
    port = int(os.getenv("STRATEGY_SERVICE_PORT", "8002"))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    log_level = os.getenv("LOG_LEVEL", "info")
    
    print(f"=" * 60)
    print(f"策略服务启动中...")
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
