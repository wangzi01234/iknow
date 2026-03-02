"""
微博内容获取模块（简化版 - 存储到数据库）
"""

from fastapi import APIRouter, HTTPException
import logging
import asyncio
from typing import Optional

import asyncpg

from app.services.repository import (
    create_task,
    update_task_status,
    update_task_metadata,
    update_weibo_task_stats,
    get_weibo_tasks,
    get_weibo_task,
    create_weibo_task,
    create_weibo_post,
    bulk_create_weibo_posts,
    get_upsert_weibo_user,
    TaskStatus
)
from app.models.models import WeiboPost, WeiboPostType, MblogType
from app.services.weibo_crawler import WeiboCrawler

# 使用统一的日志系统
logger = logging.getLogger("weibo_router")

router = APIRouter()


async def fetch_weibo_task(task_id: str, task_info: dict):
    """异步执行微博获取任务（简化版 - 存储到数据库）"""
    logger.info(f"========================================")
    logger.info(f"[New Task] 开始执行微博获取任务")
    logger.info(f"  Task ID: {task_id}")
    logger.info(f"  用户ID: {task_info.get('user_id')}")
    logger.info(f"========================================")

    try:
        await update_task_status(task_id, TaskStatus.RUNNING, "正在获取微博列表...")

        user_id = task_info["user_id"]
        crawler = WeiboCrawler()

        # 获取微博数据
        await update_task_status(task_id, TaskStatus.RUNNING, f"正在获取用户 {user_id} 的微博...")
        result = await crawler.fetch_user_posts(user_id, limit=200)

        if not result or not result.get("ok", False):
            error_msg = result.get("errmsg", "获取失败") if result else "未知错误"
            await update_task_status(task_id, TaskStatus.FAILED, error_msg)
            logger.error(f"[Task Failed] {error_msg}")
            return

        posts = result.get("posts", [])

        if not posts:
            await update_task_status(task_id, TaskStatus.FAILED, "未获取到任何微博")
            logger.error("[Task Failed] 未获取到任何微博")
            return

        # 提取用户信息
        user_data = crawler.extract_user_data(posts)

        if user_data:
            try:
                await get_upsert_weibo_user(user_data)
                logger.info(f"[User] 用户信息已保存: {user_data.get('screen_name')}")
            except asyncpg.exceptions.UndefinedTableError:
                logger.warning(
                    "表 weibo_users 不存在，跳过保存用户信息。"
                    "若需保存用户信息，请执行: alembic upgrade head"
                )
            except Exception as e:
                logger.warning(f"保存用户信息失败（任务继续）: {e}")

        # 构建博文列表用于批量插入（user_name 来自当前用户信息，表 weibo_posts 必填）
        user_name = (user_data.get("screen_name") if user_data else None) or user_id
        weibo_posts = []

        for post in posts:
            # 转换为 WeiboPost 模型
            weibo_post = WeiboPost(
                task_id=task_id,
                weibo_post_id=post.get("weibo_post_id", ""),
                user_id=user_id,
                user_name=post.get("user_name") or user_name,
                text=post.get("text"),
                short_content=post.get("short_content"),
                post_type=WeiboPostType(post.get("post_type", "text")),
                mblog_type=MblogType(post.get("mblog_type", "original")),
                created_at=post.get("created_at"),
                source=post.get("source"),
                images=post.get("images", []),
                videos=post.get("videos", []),
                pic_ids=post.get("pic_ids", []),
                pic_urls=post.get("pic_urls"),
                video_url=post.get("video_url"),
                retweeted_status=post.get("retweeted_status"),
                is_full_content_fetched=False,
                is_valuable=False,
                likes=post.get("likes", 0),
                comments=post.get("comments", 0),
                reposts=post.get("reposts", 0),
                url=post.get("url"),
                page_info=post.get("page_info"),
                is_deleted=False
            )
            weibo_posts.append(weibo_post)

        # ---------- 排查：保存前将获取到的内容打印到控制台 ----------
        logger.info(f"[排查] 准备保存，共 {len(weibo_posts)} 条微博，task_id={task_id}")
        print(f"[排查] 准备保存，共 {len(weibo_posts)} 条微博，task_id={task_id}")
        if weibo_posts:
            sample = weibo_posts[0]
            sample_info = {
                "weibo_post_id": getattr(sample, "weibo_post_id", None),
                "user_id": getattr(sample, "user_id", None),
                "text_len": len(getattr(sample, "text", "") or ""),
                "created_at": getattr(sample, "created_at", None),
            }
            logger.info(f"[排查] 首条微博摘要: {sample_info}")
            print(f"[排查] 首条微博摘要: {sample_info}")
            if len(weibo_posts) > 1:
                logger.info(f"[排查] 第2条 weibo_post_id={getattr(weibo_posts[1], 'weibo_post_id', None)}")
                print(f"[排查] 第2条 weibo_post_id={getattr(weibo_posts[1], 'weibo_post_id', None)}")
        # ---------- 排查结束 ----------

        # 批量插入博文到数据库
        logger.info(f"[排查] 步骤: 即将更新任务状态为「正在保存」")
        await update_task_status(task_id, TaskStatus.RUNNING, f"正在保存 {len(weibo_posts)} 条微博到数据库...")
        logger.info(f"[排查] 步骤: 开始调用 bulk_create_weibo_posts(weibo_posts)")
        await bulk_create_weibo_posts(weibo_posts)
        logger.info(f"[排查] 步骤: bulk_create_weibo_posts 已完成")

        # 更新任务统计
        await update_weibo_task_stats(task_id, len(weibo_posts))

        # 任务完成
        await update_task_status(task_id, TaskStatus.COMPLETED, f"完成！共保存 {len(weibo_posts)} 条微博")

        logger.info(f"========================================")
        logger.info(f"[Task Complete] 任务完成")
        logger.info(f"  获取微博数: {len(weibo_posts)}")
        logger.info(f"========================================")

    except HTTPException as e:
        msg = f"获取失败: {str(e.detail)}"
        await update_task_status(task_id, TaskStatus.FAILED, msg[:500], (str(e.detail))[:2000])
        logger.error(f"[Task Failed] HTTPException: {str(e.detail)}")
    except Exception as e:
        msg = f"获取失败: {str(e)}"
        await update_task_status(task_id, TaskStatus.FAILED, msg[:500], (str(e))[:2000])
        logger.error(f"[Task Failed] Exception: {str(e)}", exc_info=True)


@router.post("/fetch")
async def fetch_weibo_posts(data: dict):
    """创建新的微博获取任务（简化版）"""
    try:
        user_id = data.get("user_id")
        if not user_id:
            raise HTTPException(status_code=400, detail="用户ID不能为空")
        user_id = str(user_id).strip()

        # 先拉取少量数据以获取用户昵称（满足旧表 weibo_tasks 的 user_name NOT NULL）
        user_name: Optional[str] = None
        try:
            crawler = WeiboCrawler()
            result = await crawler.fetch_user_posts(user_id, limit=1)
            if result and result.get("ok") and result.get("posts"):
                user_data = crawler.extract_user_data(result["posts"])
                if user_data and user_data.get("screen_name"):
                    user_name = user_data.get("screen_name")
        except Exception as e:
            logger.warning(f"[Fetch Endpoint] 预取用户信息失败，将使用 user_id 作为 user_name: {e}")
        if not user_name:
            user_name = user_id

        # 创建任务（会生成 task_id）
        task_id = await create_weibo_task(user_id, user_name=user_name)

        logger.info(f"[Fetch Endpoint] 创建微博获取任务")
        logger.info(f"  Task ID: {task_id}")
        logger.info(f"  User ID: {user_id}")
        logger.info(f"  User Name: {user_name}")

        # 启动异步任务
        task_info = {"user_id": user_id}
        asyncio.create_task(fetch_weibo_task(task_id, task_info))

        return {"task_id": task_id, "message": "任务已创建"}

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tasks")
async def get_tasks():
    """获取所有任务"""
    task_list = await get_weibo_tasks()
    return {"tasks": task_list}


@router.get("/tasks/{task_id}")
async def get_task(task_id: str):
    """获取指定任务详情"""
    task = await get_weibo_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.get("/posts")
async def get_posts(
    user_id: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    is_valuable: Optional[bool] = None,
    is_full_content: Optional[bool] = None
):
    """获取微博列表"""
    from app.services.repository import get_weibo_posts

    posts = await get_weibo_posts(
        user_id=user_id,
        limit=limit,
        offset=offset,
        is_valuable=is_valuable,
        is_full_content=is_full_content
    )

    return {"posts": posts, "total": len(posts)}


@router.get("/posts/{post_id}")
async def get_post_detail(post_id: str):
    """获取单条微博详情"""
    from app.services.repository import get_weibo_post

    post = await get_weibo_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="微博不存在")
    return post
