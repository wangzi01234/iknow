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


class MblogType(str, Enum):
    """微博类型枚举"""
    ORIGINAL = "original"  # 原创微博
    RETWEET = "retweet"   # 转发微博
    COMMENT = "comment"    # 评论（如有）


class WeiboUser(BaseModel):
    """微博用户信息"""
    id: Optional[int] = None
    user_id: str
    screen_name: str
    description: Optional[str] = None
    followers_count: int = 0
    following_count: int = 0
    friends_count: int = 0
    statuses_count: int = 0
    verified: bool = False
    verified_reason: Optional[str] = None
    avatar_url: Optional[str] = None
    avatar_large_url: Optional[str] = None
    avatar_hd_url: Optional[str] = None
    gender: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    location: Optional[str] = None
    url: Optional[str] = None
    profile_url: Optional[str] = None
    user_type: Optional[str] = None
    mbtype: int = 0
    rank: int = 0
    raw_user_data: Optional[dict] = None
    first_seen_at: Optional[datetime] = None
    last_seen_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class WeiboTask(BaseModel):
    """微博任务详情（简化版）"""
    id: Optional[int] = None
    task_id: str
    user_id: str
    status: TaskStatus = TaskStatus.PENDING
    message: str = ""
    error: Optional[str] = None
    posts_fetched: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class WeiboPost(BaseModel):
    """微博博文数据"""
    id: Optional[int] = None
    task_id: str
    weibo_post_id: str  # 微博原始ID
    user_id: str
    user_name: str = ""  # 发布者昵称，表 weibo_posts 必填
    text: Optional[str] = None  # 正文，仅在一次请求获取全文后填充；列表接口只提供 short_content
    short_content: Optional[str] = None  # 预览内容，列表接口即有此数据
    post_type: WeiboPostType = WeiboPostType.TEXT
    mblog_type: MblogType = MblogType.ORIGINAL
    created_at: Optional[datetime] = None  # 微博发布时间（来自 API）；无则为 None，爬取时间见 imported_at
    source: Optional[str] = None
    images: list[str] = []
    videos: list[str] = []
    likes: int = 0
    comments: int = 0
    reposts: int = 0
    url: Optional[str] = None
    pic_ids: list[str] = []
    pic_urls: Optional[dict] = None
    video_url: Optional[str] = None
    retweeted_status: Optional[dict] = None
    is_full_content_fetched: bool = False  # 是否已获取全文
    is_valuable: bool = False  # 是否标记为有价值
    valuable_reason: Optional[str] = None  # 标记有价值的原因
    valuable_at: Optional[datetime] = None  # 标记有价值的时间
    page_info: Optional[dict] = None
    is_deleted: bool = False
    imported_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CreateWeiboTaskRequest(BaseModel):
    """创建微博任务请求（简化版）"""
    user_id: str


class GetWeiboPostsRequest(BaseModel):
    """获取微博列表请求"""
    user_id: Optional[str] = None
    limit: int = 50
    offset: int = 0
    is_valuable: Optional[bool] = None
    is_full_content_fetched: Optional[bool] = None
