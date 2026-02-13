"""
Database models
定义数据模型和表结构映射
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FileType(str, Enum):
    """文件类型枚举"""
    FILE = "file"
    DIRECTORY = "directory"
    SYMLINK = "symlink"


# ============================================
# 请求/响应模型
# ============================================

class TaskModule(BaseModel):
    """任务模块"""
    id: str
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    status: str = "active"
    sort_order: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class Task(BaseModel):
    """任务"""
    id: str
    module_id: str
    status: TaskStatus
    message: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    metadata: dict = {}

    class Config:
        from_attributes = True


class GitHubTask(BaseModel):
    """GitHub 任务详情"""
    task_id: str
    repo_url: str
    owner: str
    repo: str
    target_path: str = ""
    local_dir: str = "github"
    local_path: Optional[str] = None
    files_downloaded: int = 0
    directories_created: int = 0
    total_size: int = 0
    branch: str = "master"
    github_token: Optional[str] = None

    class Config:
        from_attributes = True


class FileRecord(BaseModel):
    """文件记录"""
    id: Optional[str] = None
    task_id: str
    module_id: str
    file_name: str
    file_path: str
    file_type: FileType
    file_size: Optional[int] = None
    download_url: Optional[str] = None
    html_url: Optional[str] = None
    content_hash: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskStatistics(BaseModel):
    """任务统计"""
    date: datetime
    module_id: str
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    running_tasks: int = 0
    pending_tasks: int = 0
    total_files: int = 0
    total_size: int = 0

    class Config:
        from_attributes = True


class SystemConfig(BaseModel):
    """系统配置"""
    key: str
    value: str
    description: Optional[str] = None
    value_type: str = "string"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskLog(BaseModel):
    """任务日志"""
    id: Optional[str] = None
    task_id: str
    level: str
    message: str
    details: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TaskOverview(BaseModel):
    """任务概览（视图）"""
    id: str
    module_id: str
    module_name: Optional[str] = None
    status: TaskStatus
    message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    repo_url: Optional[str] = None
    owner: Optional[str] = None
    repo: Optional[str] = None
    target_path: Optional[str] = None
    files_downloaded: Optional[int] = 0
    directories_created: Optional[int] = 0
    file_count: int = 0

    class Config:
        from_attributes = True


# ============================================
# 创建任务请求
# ============================================

class CreateGitHubTaskRequest(BaseModel):
    """创建 GitHub 任务请求"""
    repo_url: str
    target_path: str = ""
    local_dir: str = "github"
    github_token: Optional[str] = None


class CreateTaskResponse(BaseModel):
    """创建任务响应"""
    task_id: str
    status: str
    message: str


# ============================================
# Weibo 相关模型
# ============================================

class WeiboPostType(str, Enum):
    """博文类型枚举"""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    ARTICLE = "article"


class WeiboTask(BaseModel):
    """微博任务详情"""
    task_id: str
    user_id: str
    user_name: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    post_types: list[str] = []
    local_dir: str = "weibo"
    local_path: Optional[str] = None
    posts_fetched: int = 0
    posts_filtered: int = 0
    markdown_files: int = 0
    weibo_token: Optional[str] = None

    class Config:
        from_attributes = True


class WeiboPost(BaseModel):
    """微博博文数据"""
    post_id: str
    task_id: str
    user_id: str
    user_name: str
    text: Optional[str] = None
    post_type: WeiboPostType = WeiboPostType.TEXT
    created_at: str
    source: Optional[str] = None
    images: list[str] = []
    videos: list[str] = []
    likes: int = 0
    comments: int = 0
    reposts: int = 0
    url: Optional[str] = None

    class Config:
        from_attributes = True


class CreateWeiboTaskRequest(BaseModel):
    """创建微博任务请求"""
    user_id: str
    user_name: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    post_types: list[str] = []
    local_dir: str = "weibo"
    weibo_token: Optional[str] = None
