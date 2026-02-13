"""
GitHub 资源获取模块
"""

from fastapi import APIRouter, HTTPException
import os
import asyncio
import uuid
from datetime import datetime
from typing import Dict, Optional
import aiohttp
import hashlib
import logging
from urllib.parse import quote

from app.core.database import execute_query
from app.services.repository import (
    create_github_task,
    update_task_status,
    update_task_metadata,
    update_github_task_stats,
    get_github_task,
    get_github_tasks,
    TaskStatus
)
from app.models.models import GitHubTask

# 使用统一的日志系统
logger = logging.getLogger("github_router")

router = APIRouter()

# 下载目录 - 使用项目根目录下的 download
# 从 backend/app/api/v1/endpoints/github.py 向上 6 层到项目根目录
DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))), "download")
GITHUB_DIR = os.path.join(DOWNLOAD_DIR, "github")

# 确保目录存在
os.makedirs(GITHUB_DIR, exist_ok=True)


def parse_github_url(url: str) -> dict:
    """解析 GitHub 仓库 URL"""
    if not url.startswith("https://github.com/"):
        raise ValueError("无效的 GitHub URL")

    parts = url[len("https://github.com/"):].split("/")
    if len(parts) < 2:
        raise ValueError("无效的 GitHub URL")

    return {
        "owner": parts[0],
        "repo": parts[1],
        "raw_url": f"https://raw.githubusercontent.com/{parts[0]}/{parts[1]}"
    }


def get_api_headers(token: Optional[str] = None) -> dict:
    """获取 GitHub API 请求头"""
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "IKnow-GitHub-Client"
    }
    if token:
        headers["Authorization"] = f"token {token}"
    return headers


async def fetch_github_api(session: aiohttp.ClientSession, owner: str, repo: str, path: str = "",
                          token: Optional[str] = None, branch: Optional[str] = None) -> dict:
    """
    获取 GitHub API 内容
    path: 仓库内的路径，如 "src/components"
    branch: 分支名，如 "main" 或 "master"
    """
    # 构建 API URL
    if path:
        # 获取目录或文件内容
        api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
    else:
        # 获取仓库根目录
        api_url = f"https://api.github.com/repos/{owner}/{repo}/contents"

    # 添加分支参数
    params = {}
    if branch:
        params["ref"] = branch

    # 打印请求信息
    logger.info(f"========================================")
    logger.info(f"[API Request] 获取目录/文件内容")
    logger.info(f"  URL: {api_url}")
    logger.info(f"  Owner: {owner}, Repo: {repo}")
    logger.info(f"  Path: {path or '(根目录)'}")
    logger.info(f"  Branch: {branch}")
    logger.info(f"  Has Token: {'Yes' if token else 'No'}")
    logger.info(f"========================================")

    try:
        async with session.get(api_url, headers=get_api_headers(token), params=params) as response:
            logger.info(f"[API Response] Status: {response.status}")
            if response.status == 404:
                logger.warning(f"  资源不存在: {api_url}")
                return None
            response.raise_for_status()
            result = await response.json()

            # 打印响应摘要
            if isinstance(result, list):
                logger.info(f"  返回类型: 目录列表，数量: {len(result)}")
                if result:
                    first_item = result[0]
                    logger.info(f"  首项: name={first_item.get('name')}, type={first_item.get('type')}, path={first_item.get('path')}")
            elif isinstance(result, dict):
                logger.info(f"  返回类型: 文件/目录对象")
                logger.info(f"  name={result.get('name')}, type={result.get('type')}, path={result.get('path')}, size={result.get('size')}")
            else:
                logger.info(f"  返回类型: {type(result).__name__}")

            return result
    except aiohttp.ClientError as e:
        logger.error(f"[API Error] 请求失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"GitHub API 请求失败: {str(e)}")


async def download_file(session: aiohttp.ClientSession, owner: str, repo: str, file_path: str,
                       local_path: str, token: Optional[str] = None, branch: Optional[str] = None) -> dict:
    """
    下载单个文件
    file_path: 仓库内文件路径，如 "src/utils/helper.py"
    local_path: 本地保存路径，如 "github/repo/src/utils/helper.py"
    branch: 分支名，如 "main" 或 "master"
    """
    # 构建 raw content URL，包含分支，并对文件路径进行 URL 编码
    if branch:
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{quote(file_path)}"
    else:
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{quote(file_path)}"

    # 打印下载信息
    logger.info(f"[File Download] 准备下载文件")
    logger.info(f"  Raw URL: {raw_url}")
    logger.info(f"  仓库路径: {file_path}")
    logger.info(f"  分支: {branch}")
    logger.info(f"  本地路径: {local_path}")

    try:
        async with session.get(raw_url, headers=get_api_headers(token)) as response:
            logger.info(f"  响应状态: {response.status}")
            if response.status == 404:
                logger.warning(f"  文件不存在: {raw_url}")
                return {"success": False, "error": "文件不存在"}
            response.raise_for_status()
            content = await response.read()

            logger.info(f"  下载大小: {len(content)} bytes")

            # 确保目录存在
            dir_path = os.path.dirname(local_path)
            os.makedirs(dir_path, exist_ok=True)

            # 写入文件
            with open(local_path, 'wb') as f:
                f.write(content)

            # 计算文件哈希
            file_hash = hashlib.sha256(content).hexdigest()

            logger.info(f"  文件已保存: {local_path}")
            logger.info(f"  SHA256: {file_hash[:16]}...")

            return {
                "success": True,
                "size": len(content),
                "hash": file_hash,
                "local_path": local_path
            }
    except aiohttp.ClientError as e:
        logger.error(f"  下载失败: {str(e)}")
        return {"success": False, "error": str(e)}
    except IOError as e:
        logger.error(f"  文件写入失败: {str(e)}")
        return {"success": False, "error": f"文件写入失败: {str(e)}"}


async def process_directory(session: aiohttp.ClientSession, owner: str, repo: str, dir_path: str,
                           local_base_path: str, token: Optional[str] = None,
                           task_id: str = None, max_depth: int = 10, branch: Optional[str] = None) -> dict:
    """
    递归处理目录下载
    dir_path: 仓库内目录路径，如 "src/components"
    local_base_path: 本地基础路径
    max_depth: 最大递归深度，防止无限循环
    branch: 分支名，如 "main" 或 "master"
    """
    logger.info(f"[Process Directory] 开始处理目录")
    logger.info(f"  目录路径: {dir_path or '(根目录)'}")
    logger.info(f"  本地基础路径: {local_base_path}")
    logger.info(f"  剩余递归深度: {max_depth}")
    logger.info(f"  分支: {branch}")

    if max_depth <= 0:
        logger.warning("  达到最大递归深度")
        return {"files": 0, "directories": 0, "errors": ["达到最大递归深度"]}

    result = {
        "files": 0,
        "directories": 0,
        "errors": [],
        "file_list": []
    }

    # 获取目录内容
    contents = await fetch_github_api(session, owner, repo, dir_path, token, branch)

    if contents is None:
        result["errors"].append(f"目录不存在: {dir_path}")
        return result

    if isinstance(contents, dict) and contents.get("type") == "file":
        # 如果是文件而不是目录
        logger.info(f"  这是一个文件，直接下载")
        local_file_path = os.path.join(local_base_path, os.path.basename(dir_path))
        download_result = await download_file(session, owner, repo, dir_path,
                                              local_file_path, token, branch)
        if download_result["success"]:
            result["files"] += 1
            result["file_list"].append({
                "path": dir_path,
                "local_path": local_file_path,
                "size": download_result["size"],
                "hash": download_result["hash"]
            })
        else:
            result["errors"].append(f"文件下载失败 {dir_path}: {download_result['error']}")
        return result

    if not isinstance(contents, list):
        result["errors"].append(f"意外的响应类型: {dir_path}")
        return result

    logger.info(f"  目录包含 {len(contents)} 个项目")

    # 处理目录中的每个项目
    for item in contents:
        name = item.get("name")
        item_type = item.get("type")
        item_path = item.get("path")  # GitHub 返回的完整路径

        logger.info(f"    处理项目: {name} ({item_type})")

        # 构建本地路径
        if dir_path:
            # 去掉 dir_path 前缀，得到相对路径
            if item_path.startswith(dir_path):
                relative_path = item_path[len(dir_path):].lstrip("/")
            else:
                relative_path = name
        else:
            relative_path = name

        local_item_path = os.path.join(local_base_path, relative_path)

        if item_type == "file":
            # 下载文件
            download_result = await download_file(session, owner, repo, item_path,
                                                  local_item_path, token, branch)
            if download_result["success"]:
                result["files"] += 1
                result["file_list"].append({
                    "path": item_path,
                    "local_path": local_item_path,
                    "size": download_result["size"],
                    "hash": download_result["hash"]
                })

                # 更新任务进度
                if task_id:
                    await update_task_status(task_id, TaskStatus.RUNNING, f"已下载 {result['files']} 个文件...")

            else:
                result["errors"].append(f"文件下载失败 {item_path}: {download_result['error']}")

        elif item_type == "dir":
            # 创建本地目录
            os.makedirs(local_item_path, exist_ok=True)
            result["directories"] += 1

            # 递归处理子目录
            sub_result = await process_directory(
                session, owner, repo, item_path,
                local_base_path, token, task_id, max_depth - 1, branch
            )
            result["files"] += sub_result["files"]
            result["directories"] += sub_result["directories"]
            result["errors"].extend(sub_result["errors"])
            result["file_list"].extend(sub_result["file_list"])

    logger.info(f"[Process Directory] 完成")
    logger.info(f"  本目录统计: 文件={result['files']}, 目录={result['directories']}, 错误={len(result['errors'])}")

    return result


async def download_github_task(task_id: str, task_info: dict):
    """异步执行 GitHub 下载任务"""
    logger.info(f"========================================")
    logger.info(f"[New Task] 开始执行下载任务")
    logger.info(f"  Task ID: {task_id}")
    logger.info(f"  仓库 URL: {task_info.get('repo_url')}")
    logger.info(f"  目标路径: {task_info.get('target_path') or '(根目录)'}")
    logger.info(f"  本地目录: {task_info.get('local_dir')}")
    logger.info(f"========================================")

    async with aiohttp.ClientSession() as session:
        try:
            await update_task_status(task_id, TaskStatus.RUNNING, "正在获取仓库信息...")

            # 解析 URL
            repo_info = parse_github_url(task_info["repo_url"])
            owner = repo_info["owner"]
            repo = repo_info["repo"]
            target_path = task_info.get("target_path", "").strip("/")
            local_dir = task_info.get("local_dir", "github")
            github_token = task_info.get("github_token", None)

            logger.info(f"[Task Info] 解析结果")
            logger.info(f"  Owner: {owner}")
            logger.info(f"  Repo: {repo}")
            logger.info(f"  Target Path: {target_path or '(下载整个仓库)'}")

            # 创建本地目录结构: github/owner/repo/
            repo_local_path = os.path.join(GITHUB_DIR, local_dir, owner, repo)
            os.makedirs(repo_local_path, exist_ok=True)
            logger.info(f"  本地保存路径: {repo_local_path}")

            await update_github_task_stats(task_id, 0, 0, repo_local_path)
            await update_task_status(task_id, TaskStatus.RUNNING, f"正在下载 {owner}/{repo}...")

            # 获取默认分支
            repo_info_api = await fetch_github_api(
                session, owner, repo, token=github_token,
                branch=task_info.get("branch", "master")
            )

            if repo_info_api and isinstance(repo_info_api, dict):
                default_branch = repo_info_api.get("default_branch", "master")
            else:
                default_branch = task_info.get("branch", "master")

            logger.info(f"  默认分支: {default_branch}")

            # 递归下载目录
            result = await process_directory(
                session, owner, repo, target_path,
                repo_local_path, github_token, task_id, max_depth=20, branch=default_branch
            )

            # 更新任务状态
            if result["errors"]:
                await update_task_status(task_id, TaskStatus.COMPLETED, f"下载完成，但有 {len(result['errors'])} 个错误")
                await update_task_metadata(task_id, {"errors": result["errors"]})
            else:
                await update_task_status(task_id, TaskStatus.COMPLETED, "下载完成完全")

            await update_github_task_stats(task_id, result["files"], result["directories"], repo_local_path)
            await update_task_metadata(task_id, {
                "file_list": result["file_list"],
                "total_size": sum(f["size"] for f in result["file_list"])
            })

            logger.info(f"========================================")
            logger.info(f"[Task Complete] 任务完成")
            logger.info(f"  下载文件数: {result['files']}")
            logger.info(f"  创建目录数: {result['directories']}")
            logger.info(f"  错误数: {len(result['errors'])}")
            logger.info(f"========================================")

        except HTTPException as e:
            await update_task_status(task_id, TaskStatus.FAILED, f"下载失败: {str(e.detail)}", str(e.detail))
            logger.error(f"[Task Failed] HTTPException: {str(e.detail)}")
        except Exception as e:
            await update_task_status(task_id, TaskStatus.FAILED, f"下载失败: {str(e)}", str(e))
            logger.error(f"[Task Failed] Exception: {str(e)}", exc_info=True)


@router.post("/fetch")
async def fetch_github_repo(data: dict):
    """创建新的 GitHub 获取任务"""
    try:
        repo_url = data.get("repo_url")
        target = data.get("target_path", "")
        local_dir = data.get("local_dir", "github")
        github_token = data.get("github_token")
        branch = data.get("branch", "master")

        if not repo_url:
            raise HTTPException(status_code=400, detail="仓库地址不能为空")

        # 解析仓库信息
        repo_info = parse_github_url(repo_url)

        # 创建任务 ID
        task_id = str(uuid.uuid4())

        # 创建数据库任务
        github_task = GitHubTask(
            task_id=task_id,
            repo_url=repo_url,
            owner=repo_info["owner"],
            repo=repo_info["repo"],
            target_path=target,
            local_dir=local_dir,
            github_token=github_token,
            branch=branch
        )
        await create_github_task(github_task)

        logger.info(f"[Fetch Endpoint] 创建下载任务")
        logger.info(f"  Task ID: {task_id}")
        logger.info(f"  Repo URL: {repo_url}")
        logger.info(f"  Target Path: {target}")
        logger.info(f"  Local Dir: {local_dir}")

        # 启动异步任务，传入任务信息
        task_info = {
            "repo_url": repo_url,
            "owner": repo_info["owner"],
            "repo": repo_info["repo"],
            "target_path": target,
            "local_dir": local_dir,
            "github_token": github_token,
            "branch": branch
        }
        asyncio.create_task(download_github_task(task_id, task_info))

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
    task_list = await get_github_tasks()
    return {"tasks": task_list}


@router.get("/tasks/{task_id}")
async def get_task(task_id: str):
    """获取指定任务详情"""
    task = await get_github_task(task_id)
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
    """浏览本地 GitHub 目录"""
    directories = []

    try:
        for entry in os.scandir(GITHUB_DIR):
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
    dir_name: 固定使用 'github'
    path: 相对于 GITHUB_DIR 的路径，如 'hehonghui/awesome-english-ebooks'
    """
    logger.info(f"[Browse] dir_name={dir_name}, path={path}")
    logger.info(f"[Browse] GITHUB_DIR={GITHUB_DIR}")

    # 安全检查：确保 dir_name 是 'github'
    if dir_name != "github":
        raise HTTPException(status_code=400, detail="只支持浏览 github 目录")

    # 构建目标路径
    if path:
        target_dir = os.path.join(GITHUB_DIR, path)
    else:
        target_dir = GITHUB_DIR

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
