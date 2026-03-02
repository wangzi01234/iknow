# weibo_posts 表字段说明（已按 005 迁移整理）

- **text**：正文，**仅在一次请求获取全文后**由 `update_weibo_post_full_content` 填充；列表接口只提供 **short_content**（预览）。
- **created_at**：**微博发布时间**（来自 API）；可空，解析失败或无则 NULL；**爬取/入库时间**由 **imported_at** 表示。
- 冗余列 **markdown_path、keywords、sentiment_score、tags、location、device、raw_data** 已删除（迁移 005）。

---

## 当前字段一览

| 字段 | 说明 |
|------|------|
| id, task_id, weibo_post_id, user_id, user_name | 主键/关联/去重/展示 |
| text | 正文，仅全文接口填充 |
| short_content | 预览内容，列表接口即有 |
| post_type, mblog_type, created_at, source | 类型与发布时间（created_at 可空） |
| images, videos, pic_ids, pic_urls, video_url | 媒体 |
| likes, comments, reposts, url | 统计与链接 |
| is_full_content_fetched, is_valuable, valuable_reason, valuable_at | 全文与价值标记 |
| page_info, retweeted_status | 分页/转发信息 |
| is_deleted | 软删除 |
| imported_at | 入库时间（爬取时间） |
