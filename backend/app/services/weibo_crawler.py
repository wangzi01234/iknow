"""
微博爬虫服务
从微博 API 获取数据并解析
Cookie 仅从环境变量 WEIBO_COOKIE 读取，禁止在代码中硬编码。
"""

import os
import re
import aiohttp
import logging
import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime
import json

logger = logging.getLogger("weibo_crawler")


def _get_weibo_cookie() -> str:
    """从环境变量读取微博 Cookie，禁止硬编码避免泄露。"""
    return os.environ.get("WEIBO_COOKIE", "").strip()


def get_headers(cookie: Optional[str] = None) -> Dict[str, str]:
    """根据浏览器请求头构建，cookie 来自环境变量 WEIBO_COOKIE（不传则自动读取）。"""
    c = (cookie or _get_weibo_cookie()) or ""
    return {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7;q=0.9,*/*;q=0.1",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
        "cache-control": "max-age=0",
        "cookie": c,
        "priority": "u=0, i",
        "sec-ch-ua": '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36"
    }


def clean_weibo_text(text: Optional[str]) -> str:
    """清理微博文本中的HTML标签和转义字符"""
    if not text:
        return ""

    # 移除HTML标签
    text = re.sub(r'<[^>]+>', '', text)

    # 移除转义字符
    text = text.replace('\\n', '\n').replace('\\t', '  ').replace('\\"', '"').replace("\\'", "'")

    return text


def format_number(num: Any) -> str:
    """格式化数字，支持中文单位"""
    if num is None:
        return "0"

    # 如果是字符串，检查是否包含中文单位
    if isinstance(num, str):
        if '万' in num or '亿' in num:
            return num
        # 尝试转换为数字
        try:
            num = float(num)
        except:
            return num

    # 如果已经是数字，格式化
    try:
        return f"{int(num):,}"
    except:
        return str(num)


class WeiboCrawler:
    """微博爬虫类，Cookie 仅从环境变量 WEIBO_COOKIE 获取。"""

    def __init__(self, cookie: Optional[str] = None):
        self.cookie = cookie or _get_weibo_cookie()
        self.headers = get_headers(self.cookie)

    async def fetch_container_data(self, container_id: str, since_id: Optional[str] = None) -> Optional[Dict]:
        """获取容器数据（微博列表）"""
        url = f"https://m.weibo.cn/api/container/getIndex?containerid={container_id}"

        if since_id:
            url += f"&since_id={since_id}"

        logger.info(f"请求微博容器: {url}")

        try:
            async with aiohttp.ClientSession(headers=self.headers, timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.get(url) as response:
                    if response.status != 200:
                        logger.error(f"请求失败: {response.status}")
                        return None

                    data = await response.json()
                    return data

        except asyncio.TimeoutError:
            logger.error("请求超时")
            return None
        except aiohttp.ClientError as e:
            logger.error(f"请求异常: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析错误: {e}")
            return None
        except Exception as e:
            logger.error(f"未知错误: {e}")
            return None

    def parse_mblog_from_card(self, card: Dict) -> Optional[Dict]:
        """从卡片中解析微博数据"""
        if "mblog" not in card:
            return None

        mblog = card["mblog"]
        post_id = str(mblog.get("id", ""))

        if not post_id:
            return None

        # 获取用户信息
        user = mblog.get("user", {})
        user_id = str(user.get("id", ""))
        user_name = user.get("screen_name", "")

        # 列表接口只提供预览内容，正文需后续单独请求获取
        raw_preview = clean_weibo_text(mblog.get("text_raw") or mblog.get("text", ""))
        short_content = raw_preview[:200] + "..." if len(raw_preview) > 200 else raw_preview
        # text 不在此处填充，仅在一次请求获取全文后由 update_weibo_post_full_content 写入
        text = None

        # 微博发布时间（来自 API）；解析失败则为 None，由库表 imported_at 表示爬取时间
        created_at_str = mblog.get("created_at", "")
        created_at = None
        if created_at_str:
            try:
                created_at = datetime.strptime(created_at_str, "%a %b %d %H:%M:%S %z")
            except ValueError:
                try:
                    created_at = datetime.strptime(created_at_str, "%a %b %d %H:%M:%S")
                except ValueError:
                    pass

        # 获取来源
        source = clean_weibo_text(mblog.get("source", ""))

        # 获取统计数据
        likes = int(mblog.get("attitudes_count", 0))
        comments = int(mblog.get("comments_count", 0))
        reposts = int(mblog.get("reposts_count", 0))

        # 获取图片
        pic_ids = mblog.get("pic_ids", [])
        images = []
        pic_urls = {}
        pics = mblog.get("pics", [])

        for pic in pics:
            large_pic = pic.get("large", pic.get("bmiddle", pic.get("middle", pic.get("thumbnail", {}))))
            pic_url = large_pic.get("url", "")
            if pic_url:
                images.append(pic_url)
                pic_urls[large_pic.get("pid", "")] = {
                    "url": pic_url,
                    "large": pic.get("large", {}).get("url", ""),
                    "middle": pic.get("bmiddle", pic.get("middle", {})).get("url", ""),
                    "thumbnail": pic.get("thumbnail", {}).get("url", ""),
                }

        # 获取视频
        videos = []
        page_info = mblog.get("page_info") or {}

        video_url = None
        if page_info and "media_info" in page_info:
            media_info = page_info["media_info"]
            if "video_info" in media_info:
                video_info_data = media_info["video_info"]
                video_url = video_info_data.get("url", "")
                videos.append(video_url)

        # 构建微博URL
        bid = mblog.get("bid", post_id)
        weibo_url = f"https://weibo.cn/{user_id}/{bid}"

        # 判断博文类型
        post_type = "text"
        if images:
            post_type = "image"
        elif videos:
            post_type = "video"
        elif page_info and "page_title" in page_info:
            post_type = "article"

        # 判断微博类型（原创/转发）
        mblog_type = "original"
        if "retweeted_status" in mblog:
            mblog_type = "retweet"

        # 获取转发信息
        retweeted_status = mblog.get("retweeted_status")

        return {
            "weibo_post_id": post_id,
            "user_id": user_id,
            "user_name": user_name,
            "text": text,  # 列表接口不提供正文，仅 short_content
            "short_content": short_content,
            "post_type": post_type,
            "mblog_type": mblog_type,
            "created_at": created_at,
            "source": source,
            "images": images,
            "videos": videos,
            "pic_ids": [str(pid) for pid in pic_ids] if pic_ids else [],
            "pic_urls": pic_urls,
            "video_url": video_url,
            "retweeted_status": (retweeted_status if retweeted_status else None),
            "is_full_content_fetched": False,
            "is_valuable": False,
            "likes": likes,
            "comments": comments,
            "reposts": reposts,
            "url": weibo_url,
            "page_info": page_info if page_info else None,
            "is_deleted": False,
            "user_data": user  # 保存用户数据用于后续处理
        }

    def parse_response(self, data: Dict) -> Dict[str, Any]:
        """解析微博API响应"""
        result = {
            "ok": False,
            "errmsg": None,
            "posts": [],
            "total": 0,
            "since_id": None,
            "user_data": None
        }

        # 检查响应状态
        ok = data.get("ok", 0)
        result["ok"] = ok == 1

        if ok != 1:
            result["errmsg"] = data.get("errmsg", "未知错误")
            return result

        # 解析数据
        if "data" not in data:
            return result

        container_data = data["data"]

        # 获取容器信息
        if "cardlistInfo" in container_data:
            info = container_data["cardlistInfo"]
            result["total"] = info.get("total", 0)
            result["since_id"] = info.get("since_id")

        # 解析卡片（微博列表）
        cards = container_data.get("cards", [])
        posts = []

        for card in cards:
            post = self.parse_mblog_from_card(card)
            if post:
                posts.append(post)

        result["posts"] = posts

        return result

    async def fetch_user_posts(self, container_id: str, limit: int = 100) -> Dict[str, Any]:
        """获取用户微博（支持分页）"""
        all_posts = []
        since_id = None
        total_fetched = 0

        while total_fetched < limit:
            result = await self.fetch_container_data(container_id, since_id)

            if not result or not result.get("ok", False):
                break

            parsed = self.parse_response(result)
            posts = parsed.get("posts", [])

            if not posts:
                break

            all_posts.extend(posts)
            total_fetched += len(posts)

            # 检查是否已获取足够
            if total_fetched >= limit:
                break

            # 获取下一页的 since_id
            since_id = parsed.get("since_id")

            if not since_id:
                break

            logger.info(f"已获取 {total_fetched} 条微博...")

        return {
            "ok": True,
            "posts": all_posts,
            "total": total_fetched
        }

    def extract_user_data(self, posts: List[Dict]) -> Optional[Dict]:
        """从微博数据中提取用户信息"""
        if not posts:
            return None

        # 获取第一条微博中的用户信息
        for post in posts:
            if "user_data" in post and post["user_data"]:
                user = post["user_data"]
                return {
                    "id": user.get("id", ""),
                    "screen_name": user.get("screen_name", ""),
                    "description": clean_weibo_text(user.get("description", "")),
                    "followers_count": user.get("followers_count", 0),
                    "following_count": user.get("following_count", 0),
                    "friends_count": user.get("friends_count", 0),
                    "statuses_count": user.get("statuses_count", 0),
                    "verified": user.get("verified", False),
                    "verified_reason": user.get("verified_reason", ""),
                    "avatar_url": user.get("avatar_url", ""),
                    "avatar_large_url": user.get("avatar_large", ""),
                    "avatar_hd_url": user.get("avatar_hd_url", ""),
                    "gender": user.get("gender", ""),
                    "province": user.get("province", ""),
                    "city": user.get("city", ""),
                    "location": user.get("location", ""),
                    "url": user.get("url", ""),
                    "profile_url": user.get("profile_url", ""),
                    "user_type": user.get("user_type", ""),
                    "mbtype": user.get("mbtype", 0),
                    "rank": user.get("rank", 0),
                    "raw_user_data": user
                }

        return None
