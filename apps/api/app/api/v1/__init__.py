"""API v1 路由"""
from fastapi import APIRouter

from app.api.v1.endpoints import auth, feeds, papers, ai_providers, chat

api_router = APIRouter()

# 注册各模块路由
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(feeds.router, prefix="/feeds", tags=["Feeds"])
api_router.include_router(papers.router, prefix="/papers", tags=["Papers"])
api_router.include_router(ai_providers.router, prefix="/ai/providers", tags=["AI Providers"])
api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
