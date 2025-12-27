#!/bin/bash

# 数据库初始化脚本

echo "🗄️  初始化数据库..."

# 等待 Postgres 启动
until PGPASSWORD=$POSTGRES_PASSWORD psql -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -c '\q' 2>/dev/null; do
  echo "等待 Postgres 启动..."
  sleep 2
done

echo "✓ Postgres 已启动"

# 运行迁移
cd apps/api
alembic upgrade head

echo "✓ 数据库迁移完成"
echo ""
echo "数据库已准备就绪!"
