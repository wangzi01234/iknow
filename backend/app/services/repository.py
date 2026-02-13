"""
Database repository module
提供数据库操作的封装函数
"""

from typing import Optional, List
from datetime import datetime
import json
from app.core.database import execute_query, execute_command, get_connection, release_connection
from app.models.models import Task, TaskStatus, GitHubTask, FileRecord, TaskOverview, WeiboTask


# ============================================
# 任务相关操作
# ============================================

async def get_module_id_by_name(module_name: str) -> Optional[int]:
    """根据模块名称获取模块ID"""
    query = "SELECT id FROM task_modules WHERE name = $1 LIMIT 1"
    results = await execute_query(query, module_name)
    return results[0]["id"] if results else None


async def create_task(
    task_id: str,
    module_id: str,
    status: TaskStatus = TaskStatus.PENDING,
    message: str = "任务已创建",
    metadata: dict = None
) -> bool:
    """创建任务"""
    if metadata is None:
        metadata = {}
    # 使用 json.dumps 确保 dict 被正确序列化
    metadata_json = json.dumps(metadata)
    query = """
        INSERT INTO tasks (id, module_id, status, message, metadata)
        VALUES ($1, $2, $3, $4, $5::jsonb)
    """
    await execute_command(query, task_id, module_id, status.value, message, metadata_json)
    return True


async def update_task_status(
    task_id: str,
    status: TaskStatus,
    message: Optional[str] = None,
    error: Optional[str] = None
) -> bool:
    """更新任务状态"""
    updates = ["status = $2", "updated_at = CURRENT_TIMESTAMP"]
    params = [task_id, status.value]
    param_idx = 3

    if message is not None:
        updates.append(f"message = ${param_idx}")
        params.append(message)
        param_idx += 1

    if error is not None:
        updates.append(f"error = ${param_idx}")
        params.append(error)
        param_idx += 1

    if status == TaskStatus.COMPLETED:
        updates.append("completed_at = CURRENT_TIMESTAMP")

    query = f"""
        UPDATE tasks
        SET {', '.join(updates)}
        WHERE id = $1
    """

    await execute_command(query, *params)
    return True


async def update_task_metadata(
    task_id: str,
    metadata: dict
) -> bool:
    """更新任务元数据"""
    metadata_json = json.dumps(metadata)
    query = """
        UPDATE tasks
        SET metadata = metadata || $2::jsonb,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = $1
    """
    await execute_command(query, task_id, metadata_json)
    return True


async def get_task(task_id: str) -> Optional[dict]:
    """获取任务"""
    query = "SELECT * FROM tasks WHERE id = $1"
    results = await execute_query(query, task_id)
    return results[0] if results else None


async def get_tasks(
    module_id: Optional[str] = None,
    status: Optional[TaskStatus] = None,
    limit: int = 100
) -> list[dict]:
    """获取任务列表"""
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []
    param_idx = 1

    if module_id:
        query += f" AND module_id = ${param_idx}"
        params.append(module_id)
        param_idx += 1

    if status:
        query += f" AND status = ${param_idx}"
        params.append(status.value)
        param_idx += 1

    query += f" ORDER BY created_at DESC LIMIT ${param_idx}"
    params.append(limit)

    return await execute_query(query, *params)


async def delete_task(task_id: str) -> bool:
    """删除任务（级联删除相关数据）"""
    query = "DELETE FROM tasks WHERE id = $1"
    await execute_command(query, task_id)
    return True


# ============================================
# GitHub 任务相关操作
# ============================================

async def create_github_task(task: GitHubTask) -> bool:
    """创建 GitHub 任务"""
    # 获取模块ID
    module_id = await get_module_id_by_name("github")
    if module_id is None:
        raise ValueError("GitHub模块不存在，请先初始化数据库")

    # 先创建主任务
    await create_task(
        task.task_id,
        module_id,
        TaskStatus.PENDING,
        "任务已创建，等待执行..."
    )

    # 再创建 GitHub 任务详情
    query = """
        INSERT INTO github_tasks (task_id, repo_url, owner, repo, target_path, local_dir, github_token, branch)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    """
    await execute_command(
        query,
        task.task_id,
        task.repo_url,
        task.owner,
        task.repo,
        task.target_path,
        task.local_dir,
        task.github_token,
        task.branch
    )
    return True


async def update_github_task_stats(
    task_id: str,
    files_downloaded: int,
    directories_created: int,
    local_path: Optional[str] = None
) -> bool:
    """更新 GitHub 任务统计"""
    updates = ["files_downloaded = $2", "directories_created = $3"]
    params = [task_id, files_downloaded, directories_created]

    if local_path:
        updates.append("local_path = $4")
        params.append(local_path)

    query = f"""
        UPDATE github_tasks
        SET {', '.join(updates)}
        WHERE task_id = $1
    """

    await execute_command(query, *params)

    # 同步更新主任务元数据
    await update_task_metadata(task_id, {
        "files_downloaded": files_downloaded,
        "directories_created": directories_created,
        "local_path": local_path
    })

    return True


async def get_github_task(task_id: str) -> Optional[dict]:
    """获取 GitHub 任务详情"""
    query = """
        SELECT gt.*, t.status, t.message, t.error, t.created_at, t.updated_at, t.completed_at
        FROM github_tasks gt
        JOIN tasks t ON gt.task_id = t.id
        WHERE gt.task_id = $1
    """
    results = await execute_query(query, task_id)
    return results[0] if results else None


async def get_github_tasks(limit: int = 100) -> list[dict]:
    """获取所有 GitHub 任务"""
    query = """
        SELECT gt.*, t.status, t.message, t.error, t.created_at, t.updated_at, t.completed_at
        FROM github_tasks gt
        JOIN tasks t ON gt.task_id = t.id
        ORDER BY t.created_at DESC
        LIMIT $1
    """
    return await execute_query(query, limit)


# ============================================
# 文件记录相关操作
# ============================================

async def create_file_record(file: FileRecord) -> bool:
    """创建文件记录"""
    query = """
        INSERT INTO files (task_id, module_id, file_name, file_path, file_type, file_size, download_url, html_url, content_hash)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
    """
    await execute_command(
        query,
        file.task_id,
        file.module_id,
        file.file_name,
        file.file_path,
        file.file_type.value,
        file.file_size,
        file.download_url,
        file.html_url,
        file.content_hash
    )
    return True


async def bulk_create_files(files: list[FileRecord]) -> bool:
    """批量创建文件记录"""
    conn = await get_connection()
    try:
        async with conn.transaction():
            for file in files:
                query = """
                    INSERT INTO files (task_id, module_id, file_name, file_path, file_type, file_size, download_url, html_url, content_hash)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """
                await conn.execute(
                    query,
                    file.task_id,
                    file.module_id,
                    file.file_name,
                    file.file_path,
                    file.file_type.value,
                    file.file_size,
                    file.download_url,
                    file.html_url,
                    file.content_hash
                )
        return True
    except Exception:
        raise
    finally:
        await release_connection(conn)


async def get_task_files(task_id: str) -> list[dict]:
    """获取任务的文件列表"""
    query = """
        SELECT * FROM files
        WHERE task_id = $1
        ORDER BY file_path
    """
    return await execute_query(query, task_id)


# ============================================
# 任务概览相关操作
# ============================================

async def get_task_overview(limit: int = 100) -> list[dict]:
    """获取任务概览"""
    query = """
        SELECT * FROM task_overview
        ORDER BY created_at DESC
        LIMIT $1
    """
    return await execute_query(query, limit)


async def get_task_overview_by_module(module_id: str, limit: int = 100) -> list[dict]:
    """根据模块获取任务概览"""
    query = """
        SELECT * FROM task_overview
        WHERE module_id = $1
        ORDER BY created_at DESC
        LIMIT $2
    """
    return await execute_query(query, module_id, limit)


# ============================================
# 系统配置相关
# ============================================

async def get_config(key: str) -> Optional[str]:
    """获取配置项"""
    query = "SELECT value FROM system_config WHERE key = $1"
    results = await execute_query(query, key)
    return results[0]["value"] if results else None


async def set_config(key: str, value: str, value_type: str = "string") -> bool:
    """设置配置项"""
    query = """
        INSERT INTO system_config (key, value, value_type)
        VALUES ($1, $2, $3)
        ON CONFLICT (key) DO UPDATE
        SET value = EXCLUDED.value,
            value_type = EXCLUDED.value_type,
            updated_at = CURRENT_TIMESTAMP
    """
    await execute_command(query, key, value, value_type)
    return True


async def get_all_configs() -> list[dict]:
    """获取所有配置"""
    return await execute_query("SELECT * FROM system_config ORDER BY key")


# ============================================
# Weibo 任务相关操作
# ============================================

async def create_weibo_task(task: WeiboTask) -> bool:
    """创建微博任务"""
    # 获取模块ID
    module_id = await get_module_id_by_name("weibo")
    if module_id is None:
        raise ValueError("Weibo模块不存在，请先初始化数据库")

    # 先创建主任务
    await create_task(
        task.task_id,
        module_id,
        TaskStatus.PENDING,
        "任务已创建，等待执行..."
    )

    # 再创建微博任务详情
    post_types_json = json.dumps(task.post_types) if task.post_types else []

    # 处理日期转换
    start_date_obj = None
    end_date_obj = None
    if task.start_date:
        start_date_obj = datetime.strptime(task.start_date, "%Y-%m-%d").date()
    if task.end_date:
        end_date_obj = datetime.strptime(task.end_date, "%Y-%m-%d").date()

    query = """
        INSERT INTO weibo_tasks (task_id, user_id, user_name, start_date, end_date, post_types, local_dir, weibo_token)
        VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7, $8)
    """
    await execute_command(
        query,
        task.task_id,
        task.user_id,
        task.user_name,
        start_date_obj,
        end_date_obj,
        post_types_json,
        task.local_dir,
        task.weibo_token
    )
    return True


async def update_weibo_task_stats(
    task_id: str,
    posts_fetched: int,
    posts_filtered: int,
    markdown_files: int,
    local_path: Optional[str] = None
) -> bool:
    """更新微博任务统计"""
    updates = ["posts_fetched = $2", "posts_filtered = $3", "markdown_files = $4"]
    params = [task_id, posts_fetched, posts_filtered, markdown_files]

    if local_path:
        updates.append("local_path = $5")
        params.append(local_path)

    query = f"""
        UPDATE weibo_tasks
        SET {', '.join(updates)}
        WHERE task_id = $1
    """

    await execute_command(query, *params)

    # 同步更新主任务元数据
    await update_task_metadata(task_id, {
        "posts_fetched": posts_fetched,
        "posts_filtered": posts_filtered,
        "markdown_files": markdown_files,
        "local_path": local_path
    })

    return True


async def get_weibo_task(task_id: str) -> Optional[dict]:
    """获取微博任务详情"""
    query = """
        SELECT wt.*, t.status, t.message, t.error, t.created_at, t.updated_at, t.completed_at
        FROM weibo_tasks wt
        JOIN tasks t ON wt.task_id = t.id
        WHERE wt.task_id = $1
    """
    results = await execute_query(query, task_id)
    return results[0] if results else None


async def get_weibo_tasks(limit: int = 100) -> list[dict]:
    """获取所有微博任务"""
    query = """
        SELECT wt.*, t.status, t.message, t.error, t.created_at, t.updated_at, t.completed_at
        FROM weibo_tasks wt
        JOIN tasks t ON wt.task_id = t.id
        ORDER BY t.created_at DESC
        LIMIT $1
    """
    return await execute_query(query, limit)
