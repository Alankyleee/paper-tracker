"""FastAPI 主应用"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.api.v1 import api_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print("Starting Papers RSS API...")
    yield
    # 关闭时
    print("Shutting down Papers RSS API...")


# 创建 FastAPI 应用
app = FastAPI(
    title="Papers RSS API",
    description="期刊 RSS 追踪与 AI 对话平台",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
    default_response_class=ORJSONResponse,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "version": "0.1.0",
        "dependencies": {
            "db": "ok",  # TODO: 实际检查数据库连接
            "redis": "ok",  # TODO: 实际检查 Redis 连接
        },
    }


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "Papers RSS API",
        "docs": "/docs",
        "version": "0.1.0",
    }
