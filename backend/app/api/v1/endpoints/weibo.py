"""
微博内容获取模块
"""

from fastapi import APIRouter, HTTPException
import os
import asyncio
import uuid
from datetime import datetime
from typing import Optional, List
import logging

from app.core.database import execute_query
from app.services.repository import (
    create_task,
    update_task_status,
    update_task_metadata,
    update_weibo_task_stats,
    get_weibo_task,
    get_weibo_tasks,
    create_weibo_task,
    TaskStatus
)
from app.models.models import WeiboTask, WeiboPostType

# 使用统一的日志系统
logger = logging.getLogger("weibo_router")

router = APIRouter()

# 下载目录 - 使用项目根目录下的 download
# 从 backend/app/api/v1/endpoints/weibo.py 向上 6 层到项目根目录
DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))), "download")
WEIBO_DIR = os.path.join(DOWNLOAD_DIR, "weibo")

# 确保目录存在
os.makedirs(WEIBO_DIR, exist_ok=True)


def parse_date_range(start_date: Optional[str], end_date: Optional[str]) -> tuple:
    """解析日期范围"""
    start = None
    end = None

    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("开始日期格式错误，应为 YYYY-MM-DD")

    if end_date:
        try:
            end = datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("结束日期格式错误，应为 YYYY-MM-DD")

    if start and end and start > end:
        raise ValueError("开始日期不能晚于结束日期")

    return start, end


def filter_post_by_type(post_data: dict, post_types: list[str]) -> bool:
    """根据博文类型筛选"""
    if not post_types:
        return True

    post_type = post_data.get("type", "text")

    # 检查是否在筛选类型中
    return post_type in post_types


def filter_post_by_date(post_data: dict, start_date: Optional[datetime], end_date: Optional[datetime]) -> bool:
    """根据发表时间筛选"""
    if not start_date and not end_date:
        return True

    try:
        post_date = datetime.strptime(post_data.get("created_at", ""), "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return True

    if start_date and post_date < start_date:
        return False

    if end_date and post_date > end_date:
        return False

    return True


def generate_markdown(post_data: dict, user_name: str) -> str:
    """生成博文Markdown格式"""
    md_lines = []

    # 标题
    md_lines.append(f"# {user_name}的微博")
    md_lines.append("")

    # 发表时间
    created_at = post_data.get("created_at", "")
    md_lines.append(f"**发表时间**: {created_at}")
    md_lines.append("")

    # 来源
    source = post_data.get("source", "")
    if source:
        md_lines.append(f"**来源**: {source}")
        md_lines.append("")

    # URL
    url = post_data.get("url", "")
    if url:
        md_lines.append(f"**链接**: [{url}]({url})")
        md_lines.append("")

    # 统计数据
    likes = post_data.get("likes", 0)
    comments = post_data.get("comments", 0)
    reposts = post_data.get("reposts", 0)
    md_lines.append(f"**点赞**: {likes} | **评论**: {comments} | **转发**: {reposts}")
    md_lines.append("")

    # 正文内容
    text = post_data.get("text", "")
    if text:
        md_lines.append("---")
        md_lines.append("")
        md_lines.append("## 正文")
        md_lines.append("")
        md_lines.append(text)
        md_lines.append("")

    # 图片
    images = post_data.get("images", [])
    if images:
        md_lines.append("---")
        md_lines.append("")
        md_lines.append("## 图片")
        md_lines.append("")
        for i, img_url in enumerate(images, 1):
            md_lines.append(f"![图片{i}]({img_url})")
            md_lines.append("")

    # 视频
    videos = post_data.get("videos", [])
    if videos:
        md_lines.append("---")
        md_lines.append("")
        md_lines.append("## 视频")
        md_lines.append("")
        for i, video_url in enumerate(videos, 1):
            md_lines.append(f"[视频{i}]({video_url})")
            md_lines.append("")

    return "\n".join(md_lines)


def create_mock_posts(user_id: str, user_name: str, count: int = 5) -> list[dict]:
    """创建模拟微博数据（实际应用中应调用微博API）"""
    posts = []
    now = datetime.now()

    # 模拟不同类型的博文
    sample_posts = [
        {
            "type": "text",
            "text": "今天天气真好，心情也很不错！#生活记录",
            "images": [],
            "videos": []
        },
        {
            "type": "image",
            "text": "分享一张美丽的风景照片，拍摄于周末的郊游。",
            "images": ["https://example.com/image1.jpg", "https://example.com/image2.jpg"],
            "videos": []
        },
        {
            "type": "video",
            "text": "记录了一段生活的美好瞬间，希望大家喜欢。",
            "images": [],
            "videos": ["https://example.com/video1.mp4"]
        },
        {
            "type": "text",
            "text": "学习了新的技术，感觉收获满满！要坚持下去。",
            "images": [],
            "videos": []
        },
        {
            "type": "article",
            "text": "写了一篇关于技术成长的博客文章，欢迎大家阅读交流。",
            "images": [],
            "videos": []
        }
    ]

    for i in range(count):
        sample = sample_posts[i % len(sample_posts)]
        post_time = now - datetime.timedelta(days=i, hours=i*2)

        posts.append({
            "post_id": f"{user_id}_{int(post_time.timestamp())}",
            "user_id": user_id,
            "user_name": user_name,
            "text": sample["text"],
            "type": sample["type"],
            "created_at": post_time.strftime("%Y-%m-%d %H:%M:%S"),
            "source": "iPhone 15 Pro",
            "images": sample["images"],
            "videos": sample["videos"],
            "likes": 10 + i * 5,
            "comments": 2 + i,
            "reposts": i,
            "url": f"https://weibo.com/{user_id}/{i+1}"
        })

    return posts


async def fetch_weibo_task(task_id: str, task_info: dict):
    """异步执行微博获取任务"""
    logger.info(f"========================================")
    logger.info(f"[New Task] 开始执行微博获取任务")
    logger.info(f"  Task ID: {task_id}")
    logger.info(f"  用户ID: {task_info.get('user_id')}")
    logger.info(f"  用户名: {task_info.get('user_name')}")
    logger.info(f"  日期范围: {task_info.get('start_date')} 至 {task_info.get('end_date')}")
    logger.info(f"  博文类型筛选: {task_info.get('post_types')}")
    logger.info(f"========================================")

    try:
        await update_task_status(task_id, TaskStatus.RUNNING, "正在获取微博列表...")

        user_id = task_info["user_id"]
        user_name = task_info["user_name"]
        start_date_str = task_info.get("start_date")
        end_date_str = task_info.get("end_date")
        post_types = task_info.get("post_types", [])
        local_dir = task_info.get("local_dir", "weibo")

        # 解析日期范围
        start_date, end_date = parse_date_range(start_date_str, end_date_str)

        logger.info(f"[Task Info] 解析结果")
        logger.info(f"  User ID: {user_id}")
        logger.info(f"  User Name: {user_name}")
        logger.info(f"  Start Date: {start_date or '(不限)'}")
        logger.info(f"  End Date: {end_date or '(不限)'}")
        logger.info(f"  Post Types: {post_types or '(全选)'}")

        # 创建本地目录结构: weibo/user_id/
        user_local_path = os.path.join(WEIBO_DIR, local_dir, user_id)
        os.makedirs(user_local_path, exist_ok=True)
        logger.info(f"  本地保存路径: {user_local_path}")

        await update_weibo_task_stats(task_id, 0, 0, 0, user_local_path)

        # 模拟获取微博数据（实际应用中应调用微博API）
        await update_task_status(task_id, TaskStatus.RUNNING, "正在获取微博内容...")

        # 注意：这里使用模拟数据，实际应用中需要调用微博API
        # 可能需要使用 requests/aiohttp 发起HTTP请求
        all_posts = create_mock_posts(user_id, user_name, count=10)

        await update_task_status(task_id, TaskStatus.RUNNING, f"已获取 {len(all_posts)} 条微博，正在筛选...")

        # 筛选博文
        filtered_posts = []
        for post in all_posts:
            # 按类型筛选
            if not filter_post_by_type(post, post_types):
                continue

            # 按日期筛选
            if not filter_post_by_date(post, start_date, end_date):
                continue

            filtered_posts.append(post)

        logger.info(f"  筛选结果: {len(filtered_posts)}/{len(all_posts)} 条微博")

        await update_weibo_task_stats(task_id, len(all_posts), len(filtered_posts), 0)
        await update_task_status(task_id, TaskStatus.RUNNING, f"正在保存 {len(filtered_posts)} 条微博为Markdown...")

        # 保存为Markdown文件
        markdown_count = 0
        saved_files = []

        for post in filtered_posts:
            # 生成Markdown内容
            markdown_content = generate_markdown(post, user_name)

            # 生成文件名
            file_name = f"post_{post['post_id']}.md"
            file_path = os.path.join(user_local_path, file_name)

            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(markdown_content)

            markdown_count += 1
            saved_files.append(file_path)

            logger.info(f"  已保存: {file_name}")

        # 更新任务状态
        await update_weibo_task_stats(task_id, len(all_posts), len(filtered_posts), markdown_count)
        await update_task_metadata(task_id, {
            "saved_files": saved_files,
            "total_filtered": len(filtered_posts)
        })

        await update_task_status(task_id, TaskStatus.COMPLETED, f"完成！共保存 {markdown_count} 个Markdown文件")

        logger.info(f"========================================")
        logger.info(f"[Task Complete] 任务完成")
        logger.info(f"  获取微博数: {len(all_posts)}")
        logger.info(f"  筛选后微博数: {len(filtered_posts)}")
        logger.info(f"  保存Markdown文件数: {markdown_count}")
        logger.info(f"========================================")

    except HTTPException as e:
        await update_task_status(task_id, TaskStatus.FAILED, f"获取失败: {str(e.detail)}", str(e.detail))
        logger.error(f"[Task Failed] HTTPException: {str(e.detail)}")
    except Exception as e:
        await update_task_status(task_id, TaskStatus.FAILED, f"获取失败: {str(e)}", str(e))
        logger.error(f"[Task Failed] Exception: {str(e)}", exc_info=True)


@router.post("/fetch")
async def fetch_weibo_posts(data: dict):
    """创建新的微博获取任务"""
    try:
        user_id = data.get("user_id")
        user_name = data.get("user_name")
        start_date = data.get("start_date")
        end_date = data.get("end_date")
        post_types = data.get("post_types", [])
        local_dir = data.get("local_dir", "weibo")
        weibo_token = data.get("weibo_token")

        if not user_id:
            raise HTTPException(status_code=400, detail="用户ID不能为空")
        if not user_name:
            raise HTTPException(status_code=400, detail="用户名不能为空")

        # 创建任务 ID
        task_id = str(uuid.uuid4())

        # 创建数据库任务
        weibo_task = WeiboTask(
            task_id=task_id,
            user_id=user_id,
            user_name=user_name,
            start_date=start_date,
            end_date=end_date,
            post_types=post_types,
            local_dir=local_dir,
            weibo_token=weibo_token
        )
        await create_weibo_task(weibo_task)

        logger.info(f"[Fetch Endpoint] 创建微博获取任务")
        logger.info(f"  Task ID: {task_id}")
        logger.info(f"  User ID: {user_id}")
        logger.info(f"  User Name: {user_name}")
        logger.info(f"  Date Range: {start_date} - {end_date}")
        logger.info(f"  Post Types: {post_types}")

        # 启动异步任务，传入任务信息
        task_info = {
            "user_id": user_id,
            "user_name": user_name,
            "start_date": start_date,
            "end_date": end_date,
            "post_types": post_types,
            "local_dir": local_dir,
            "weibo_token": weibo_token
        }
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


def scan_directory(path: str) -> dict:
    """扫描目录，统计文件和目录"""
    file_count = 0
    dir_count = 0

    try:
        for entry in os.scandir(path):
            if entry.is_file():
                file_count += 1
            elif entry.is_dir():
                dir_count += 1
    except PermissionError:
        pass

    return {"file_count": file_count, "dir_count": dir_count}


@router.get("/browse")
async def browse_directories():
    """浏览本地微博目录"""
    directories = []

    try:
        for entry in os.scandir(WEIBO_DIR):
            if entry.is_dir():
                stat = entry.stat()
                stats = scan_directory(entry.path)
                directories.append({
                    "name": entry.name,
                    "path": entry.path,
                    "file_count": stats["file_count"],
                    "dir_count": stats["dir_count"],
                    "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat()
                })
    except Exception as e:
        pass

    return {"directories": directories}


@router.get("/browse/{dir_name}")
async def browse_directory(dir_name: str, path: str = ""):
    """
    浏览指定目录的内容
    dir_name: 固定使用 'weibo'
    path: 相对于 WEIBO_DIR 的路径
    """
    logger.info(f"[Browse] dir_name={dir_name}, path={path}")

    # 安全检查：确保 dir_name 是 'weibo'
    if dir_name != "weibo":
        raise HTTPException(status_code=400, detail="只支持浏览 weibo 目录")

    # 构建目标路径
    if path:
        target_dir = os.path.join(WEIBO_DIR, path)
    else:
        target_dir = WEIBO_DIR

    if not os.path.exists(target_dir):
        raise HTTPException(status_code=404, detail="路径不存在")

    items = []

    try:
        for entry in os.scandir(target_dir):
            if entry.is_file():
                items.append({
                    "name": entry.name,
                    "type": "file",
                    "size": entry.stat().st_size,
                    "path": os.path.join(path, entry.name) if path else entry.name
                })
            elif entry.is_dir():
                items.append({
                    "name": entry.name,
                    "type": "directory",
                    "size": None,
                    "path": os.path.join(path, entry.name) if path else entry.name
                })

        # 按类型和名称排序（目录在前）
        items.sort(key=lambda x: (x["type"] != "directory", x["name"].lower()))

    except PermissionError:
        raise HTTPException(status_code=403, detail="无权限访问该目录")

    return {"items": items, "current_path": path}


@router.get("/file/{user_id}/{filename}")
async def get_file_content(user_id: str, filename: str):
    """获取Markdown文件内容"""
    file_path = os.path.join(WEIBO_DIR, "weibo", user_id, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return {"filename": filename, "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取文件失败: {str(e)}")
