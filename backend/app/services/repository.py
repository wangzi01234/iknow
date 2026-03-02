"""
Database repository module
提供数据库操作的封装函数
"""

from enum import Enum as StdEnum
from typing import Optional, List, Union
from datetime import datetime, date
import json
import re
from app.core.database import execute_query, execute_command, get_connection, release_connection
from app.models.models import (
    Task, TaskStatus, GitHubTask, FileRecord, TaskOverview,
    WeiboTask, WeiboUser, WeiboPost, MblogType
)


def _parse_weibo_count(value: Union[int, str, None]) -> int:
    """将微博接口返回的粉丝数等转为整数，如 '90.3万' -> 903000"""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    s = str(value).strip().replace(",", "")
    if not s:
        return 0
    m = re.match(r"^([\d.]+)\s*万", s)
    if m:
        return int(float(m.group(1)) * 10_000)
    m = re.match(r"^([\d.]+)\s*亿", s)
    if m:
        return int(float(m.group(1)) * 100_000_000)
    try:
        return int(float(s))
    except (ValueError, TypeError):
        return 0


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

    if (status == TaskStatus.COMPLETED):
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

async def _weibo_tasks_has_legacy_columns() -> bool:
    """检测 weibo_tasks 是否仍包含旧版必填列（user_name, start_date, end_date）"""
    query = """
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'weibo_tasks' AND column_name = 'user_name'
    """
    results = await execute_query(query)
    return len(results) > 0


async def create_weibo_task(
    user_id: str,
    user_name: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> str:
    """创建微博任务。若表结构含 user_name/start_date/end_date，则需传入 user_name 及日期。"""
    # 获取模块ID
    module_id = await get_module_id_by_name("weibo")
    if module_id is None:
        raise ValueError("Weibo模块不存在，请先初始化数据库")

    # 生成任务ID
    import uuid
    task_id = str(uuid.uuid4())

    # 先创建主任务
    await create_task(
        task_id,
        module_id,
        TaskStatus.PENDING,
        "任务已创建，等待执行..."
    )

    has_legacy = await _weibo_tasks_has_legacy_columns()
    if has_legacy:
        # 旧表结构：必须提供 user_name 和日期
        name = (user_name or "").strip() or str(user_id)
        sd = start_date or date(2000, 1, 1)
        ed = end_date or date(2099, 12, 31)
        query = """
            INSERT INTO weibo_tasks (task_id, user_id, user_name, start_date, end_date)
            VALUES ($1, $2, $3, $4, $5)
        """
        await execute_command(query, task_id, user_id, name, sd, ed)
    else:
        # 简化表结构：仅 task_id, user_id
        query = """
            INSERT INTO weibo_tasks (task_id, user_id)
            VALUES ($1, $2)
        """
        await execute_command(query, task_id, user_id)

    return task_id


async def update_weibo_task_stats(
    task_id: str,
    posts_fetched: int
) -> bool:
    """更新微博任务统计（简化版）"""
    query = """
        UPDATE weibo_tasks
        SET posts_fetched = $2
        WHERE task_id = $1
    """
    await execute_command(query, task_id, posts_fetched)

    # 同步更新主任务元数据
    await update_task_metadata(task_id, {
        "posts_fetched": posts_fetched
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


# ============================================
# Weibo 用户相关操作
# ============================================

async def get_upsert_weibo_user(user_data: dict) -> dict:
    """获取或创建微博用户"""
    user_id = str(user_data.get("id") or user_data.get("user_id", ""))
    if not user_id:
        raise ValueError("用户ID不能为空")

    # 检查用户是否已存在
    query = "SELECT * FROM weibo_users WHERE user_id = $1"
    results = await execute_query(query, user_id)

    if user_data.get("user"):
        user = user_data["user"]
    else:
        user = user_data

    if results:
        # 更新现有用户
        existing_user = results[0]
        updates = []
        params = []
        param_idx = 2

        # 更新 screen_name
        if user.get("screen_name"):
            updates.append(f"screen_name = ${param_idx}")
            params.append(user["screen_name"])
            param_idx += 1

        # 更新 last_seen_at
        updates.append("last_seen_at = CURRENT_TIMESTAMP")
        updates.append("updated_at = CURRENT_TIMESTAMP")

        # 更新其他可变字段
        if user.get("description"):
            updates.append(f"description = ${param_idx}")
            params.append(user["description"])
            param_idx += 1

        if user.get("followers_count") is not None:
            updates.append(f"followers_count = ${param_idx}")
            params.append(_parse_weibo_count(user.get("followers_count")))
            param_idx += 1

        if user.get("verified") is not None:
            updates.append(f"verified = ${param_idx}")
            params.append(user["verified"])
            param_idx += 1

        if updates:
            set_clause = ", ".join(updates)
            query = f"UPDATE weibo_users SET {set_clause} WHERE user_id = $1"
            await execute_command(query, user_id, *params)

        return existing_user
    else:
        # 创建新用户
        query = """
            INSERT INTO weibo_users (
                user_id, screen_name, description, followers_count, following_count,
                friends_count, statuses_count, verified, verified_reason, avatar_url,
                avatar_large_url, avatar_hd_url, gender, province, city, location,
                url, profile_url, user_type, mbtype, rank, raw_user_data
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21, $22)
            RETURNING *
        """
        result = await execute_query(
            query,
            user_id,
            user.get("screen_name", ""),
            user.get("description"),
            _parse_weibo_count(user.get("followers_count")),
            _parse_weibo_count(user.get("following_count")),
            _parse_weibo_count(user.get("friends_count")),
            _parse_weibo_count(user.get("statuses_count")),
            user.get("verified", False),
            user.get("verified_reason"),
            user.get("avatar_url"),
            user.get("avatar_large") or user.get("avatar_large_url"),
            user.get("avatar_hd_url"),
            user.get("gender"),
            user.get("province"),
            user.get("city"),
            user.get("location"),
            user.get("url"),
            user.get("profile_url"),
            user.get("user_type"),
            user.get("mbtype", 0),
            user.get("rank", 0),
            json.dumps(user_data),
        )
        return result[0] if result else None


async def get_weibo_user(user_id: str) -> Optional[dict]:
    """获取微博用户"""
    query = "SELECT * FROM weibo_users WHERE user_id = $1"
    results = await execute_query(query, user_id)
    return results[0] if results else None


async def get_weibo_users(limit: int = 100, offset: int = 0) -> list[dict]:
    """获取微博用户列表"""
    query = """
        SELECT * FROM weibo_users
        ORDER BY last_seen_at DESC
        LIMIT $1 OFFSET $2
    """
    return await execute_query(query, limit, offset)


# ============================================
# Weibo 博文相关操作
# ============================================

async def create_weibo_post(post: WeiboPost) -> bool:
    """创建微博博文记录"""
    query = """
        INSERT INTO weibo_posts (
            task_id, weibo_post_id, user_id, text, short_content, post_type,
            mblog_type, created_at, source, images, videos, pic_ids,
            pic_urls, video_url, retweeted_status, is_full_content_fetched,
            is_valuable, valuable_reason, valuable_at, page_info, is_deleted,
            likes, comments, reposts, url
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::text[],
            $11::jsonb, $12, $13::text[], $14::jsonb, $15, $16, $17, $18, $19, $20, $21, $22, $23, $24, $25)
    """
    await execute_command(
        query,
        post.task_id,
        post.weibo_post_id,
        post.user_id,
        post.text,
        post.short_content,
        post.post_type.value if isinstance(post.post_type, StdEnum) else post.post_type,
        post.mblog_type.value if isinstance(post.mblog_type, StdEnum) else post.mblog_type,
        post.created_at,
        post.source,
        post.images if post.images else [],
        post.videos if post.videos else [],
        post.pic_ids if post.pic_ids else [],
        json.dumps(post.pic_urls) if post.pic_urls else None,
        post.video_url,
        json.dumps(post.retweeted_status) if post.retweeted_status else None,
        post.is_full_content_fetched,
        post.is_valuable,
        post.valuable_reason,
        post.valuable_at,
        json.dumps(post.page_info) if post.page_info else None,
        post.is_deleted,
        post.likes,
        post.comments,
        post.reposts,
        post.url
    )
    return True


async def bulk_create_weibo_posts(posts: list[WeiboPost]) -> bool:
    """批量创建微博博文记录"""
    conn = await get_connection()
    try:
        async with conn.transaction():
            for post in posts:
                query = """
                    INSERT INTO weibo_posts (
                        task_id, weibo_post_id, user_id, user_name, text, short_content, post_type,
                        mblog_type, created_at, source, images, videos, pic_ids,
                        pic_urls, video_url, retweeted_status, is_full_content_fetched,
                        is_valuable, valuable_reason, valuable_at, page_info, is_deleted,
                        likes, comments, reposts, url
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11::text[],
                        $12::text[], $13::text[], $14::jsonb, $15, $16, $17, $18, $19, $20, $21, $22, $23, $24, $25, $26)
                    ON CONFLICT (weibo_post_id) DO UPDATE SET
                        task_id = EXCLUDED.task_id,
                        user_name = EXCLUDED.user_name,
                        text = EXCLUDED.text,
                        short_content = EXCLUDED.short_content,
                        is_full_content_fetched = EXCLUDED.is_full_content_fetched
                """
                await conn.execute(
                    query,
                    post.task_id,
                    post.weibo_post_id,
                    post.user_id,
                    post.user_name or post.user_id,
                    post.text,
                    post.short_content,
                    post.post_type.value if isinstance(post.post_type, StdEnum) else post.post_type,
                    post.mblog_type.value if isinstance(post.mblog_type, StdEnum) else post.mblog_type,
                    post.created_at,
                    post.source,
                    post.images if (post.images and len(post.images) > 0) else [],
                    post.videos if (post.videos and len(post.videos) > 0) else [],
                    post.pic_ids if (post.pic_ids and len(post.pic_ids) > 0) else [],
                    json.dumps(post.pic_urls) if post.pic_urls else None,
                    post.video_url,
                    json.dumps(post.retweeted_status) if post.retweeted_status else None,
                    post.is_full_content_fetched,
                    post.is_valuable,
                    post.valuable_reason,
                    post.valuable_at,
                    json.dumps(post.page_info) if post.page_info else None,
                    post.is_deleted,
                    post.likes,
                    post.comments,
                    post.reposts,
                    post.url
                )
        return True
    except Exception:
        raise
    finally:
        await release_connection(conn)


async def get_weibo_post(weibo_post_id: str) -> Optional[dict]:
    """获取单条微博"""
    query = "SELECT * FROM weibo_posts WHERE weibo_post_id = $1"
    results = await execute_query(query, weibo_post_id)
    return results[0] if results else None


async def get_weibo_posts(
    user_id: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    is_valuable: Optional[bool] = None,
    is_full_content: Optional[bool] = None,
    mblog_type: Optional[str] = None
) -> list[dict]:
    """获取微博列表"""
    query = "SELECT * FROM weibo_posts WHERE 1=1"
    params = []
    param_idx = 1

    if user_id:
        query += f" AND user_id = ${param_idx}"
        params.append(user_id)
        param_idx += 1

    if is_valuable is not None:
        query += f" AND is_valuable = ${param_idx}"
        params.append(is_valuable)
        param_idx += 1

    if is_full_content is not None:
        query += f" AND is_full_content_fetched = ${param_idx}"
        params.append(is_full_content)
        param_idx += 1

    if mblog_type:
        query += f" AND mblog_type = ${param_idx}"
        params.append(mblog_type)
        param_idx += 1

    query += f" AND is_deleted = FALSE ORDER BY created_at DESC LIMIT ${param_idx} OFFSET ${param_idx + 1}"
    params.extend([limit, offset])

    return await execute_query(query, *params)


async def update_weibo_post_full_content(
    weibo_post_id: str,
    full_text: str,
    pic_urls: Optional[dict] = None
) -> bool:
    """更新微博全文"""
    updates = ["text = $2", "is_full_content_fetched = TRUE"]
    params = [weibo_post_id, full_text]
    param_idx = 3

    if pic_urls:
        updates.append(f"pic_urls = ${param_idx}::jsonb")
        params.append(json.dumps(pic_urls))
        param_idx += 1

    query = f"""
        UPDATE weibo_posts
        SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
        WHERE weibo_post_id = $1
    """
    await execute_command(query, *params)
    return True


async def mark_weibo_post_valuable(
    weibo_post_id: str,
    reason: str
) -> bool:
    """标记微博为有价值"""
    query = """
        UPDATE weibo_posts
        SET is_valuable = TRUE,
            valuable_reason = $2,
            valuable_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE weibo_post_id = $1
    """
    await execute_command(query, weibo_post_id, reason)
    return True


async def get_weibo_posts_needing_full_content(limit: int = 50) -> list[dict]:
    """获取需要获取全文的微博"""
    query = """
        SELECT * FROM weibo_posts
        WHERE is_full_content_fetched = FALSE
            AND is_deleted = FALSE
            AND is_valuable = FALSE
        ORDER BY created_at DESC
        LIMIT $1
    """
    return await execute_query(query, limit)
