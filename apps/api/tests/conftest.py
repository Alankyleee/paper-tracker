"""测试配置"""
import pytest
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from testcontainers.postgres import PostgresContainer

from app.models import Base


@pytest.fixture(scope="session")
def test_db():
    """测试数据库"""
    with PostgresContainer("pgvector/pgvector:pg16") as postgres:
        yield postgres.get_connection_url()


@pytest.fixture
async def db_session(test_db) -> AsyncGenerator[AsyncSession, None]:
    """创建测试数据库会话"""
    # 将 postgresql:// 替换为 postgresql+asyncpg://
    async_db_url = test_db.replace("postgresql://", "postgresql+asyncpg://")

    engine = create_async_engine(async_db_url)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # 创建所有表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        yield session

    # 清理
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()
