"""
Database connection module
使用 asyncpg 实现异步 PostgreSQL 连接
"""

import asyncpg
from typing import Optional

# 全局连接池
_pool: Optional[asyncpg.Pool] = None


def get_database_config():
    """获取数据库配置"""
    from app.core.config import settings

    # 如果没有配置PostgreSQL，使用SQLite
    if not settings.DB_HOST or not settings.DB_USER:
        return None

    return {
        "host": settings.DB_HOST,
        "port": settings.DB_PORT,
        "user": settings.DB_USER,
        "password": settings.DB_PASSWORD,
        "database": settings.DB_NAME,
    }


async def init_pool():
    """初始化数据库连接池"""
    global _pool
    if _pool is None:
        config = get_database_config()
        if config is None:
            raise ValueError("PostgreSQL配置未设置，请在.env文件中配置DB_HOST和DB_USER")
        _pool = await asyncpg.create_pool(**config, min_size=2, max_size=10)
    return _pool


async def get_pool():
    """获取数据库连接池"""
    global _pool
    if _pool is None:
        _pool = await init_pool()
    return _pool


async def get_connection():
    """获取数据库连接"""
    pool = await get_pool()
    return await pool.acquire()


async def release_connection(conn):
    """释放数据库连接"""
    pool = await get_pool()
    await pool.release(conn)


async def execute_query(query: str, *args):
    """执行查询并返回所有结果"""
    conn = await get_connection()
    try:
        rows = await conn.fetch(query, *args)
        return [dict(row) for row in rows]
    finally:
        await release_connection(conn)


async def execute_command(query: str, *args):
    """执行命令（INSERT, UPDATE, DELETE）并返回影响的行数"""
    conn = await get_connection()
    try:
        return await conn.execute(query, *args)
    finally:
        await release_connection(conn)


async def execute_transaction(queries: list[tuple[str, tuple]]):
    """执行事务"""
    conn = await get_connection()
    try:
        async with conn.transaction():
            for query, args in queries:
                await conn.execute(query, *args)
        return True
    except Exception:
        raise
    finally:
        await release_connection(conn)


async def close_pool():
    """关闭连接池"""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
