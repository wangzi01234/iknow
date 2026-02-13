"""
IKnow Knowledge Management System - Backend
FastAPI Server
"""

import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logger import logger
from app.api.v1.endpoints import github, weibo, tasks


# Create data directory
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(PROJECT_ROOT, "download")
os.makedirs(DATA_DIR, exist_ok=True)


# Capture unhandled exceptions
def handle_exception(exc_type, exc_value, exc_traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    logger.error("Unhandled exception", exc_info=(exc_type, exc_value, exc_traceback))

sys.excepthook = handle_exception


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("🚀 IKnow Backend Server Starting...")

    # Initialize database connection pool
    try:
        from app.core.database import init_pool, close_pool
        await init_pool()
        logger.info("✅ Database connection pool initialized")
    except Exception as e:
        logger.warning(f"⚠️  Warning: Could not connect to database: {e}")
        logger.warning("   Database features may not be available")

    yield

    logger.info("👋 IKnow Backend Server Shutting down...")

    # Close database connection pool
    try:
        from app.core.database import close_pool
        await close_pool()
        logger.info("✅ Database connection pool closed")
    except Exception as e:
        logger.error(f"关闭数据库连接池失败: {e}")


# Create FastAPI application
app = FastAPI(
    title="IKnow Knowledge Management API",
    description="多渠道知识获取管理系统后端",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(github.router, prefix="/api/github", tags=["GitHub"])
app.include_router(weibo.router, prefix="/api/weibo", tags=["Weibo"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["Tasks"])


@app.get("/")
async def root():
    return {
        "message": "Welcome to IKnow Knowledge Management API",
        "version": "1.0.0",
        "modules": ["GitHub", "WeChat", "Weibo", "RSS"],
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "iknow-backend"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        log_level="info",
    )
