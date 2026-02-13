"""
通用任务管理模块
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime

router = APIRouter()

# 任务统计（示例数据）
task_stats = {
    "total": 0,
    "completed": 0,
    "running": 0,
    "failed": 0,
    "pending": 0
}


@router.get("/")
async def get_all_tasks():
    """获取所有任务统计"""
    return {
        "stats": task_stats,
        "message": "任务统计信息"
    }


@router.get("/modules")
async def get_task_modules():
    """获取支持的任务模块"""
    return {
        "modules": [
            {
                "id": "github",
                "name": "GitHub 资源获取",
                "description": "从 GitHub 仓库获取代码文件和文件夹",
                "icon": "github",
                "status": "active",
                "endpoint": "/api/github"
            },
            {
                "id": "wechat",
                "name": "微信公众号文章获取",
                "description": "获取微信公众号文章内容",
                "icon": "wechat",
                "status": "planned",
                "endpoint": "/api/wechat"
            },
            {
                "id": "weibo",
                "name": "微博内容获取",
                "description": "获取微博用户发布的内容",
                "icon": "weibo",
                "status": "planned",
                "endpoint": "/api/weibo"
            },
            {
                "id": "rss",
                "name": "RSS 网页订阅",
                "description": "订阅和获取 RSS 源内容",
                "icon": "rss",
                "status": "planned",
                "endpoint": "/api/rss"
            }
        ]
    }
