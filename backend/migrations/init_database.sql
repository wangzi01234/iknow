-- =====================================================
-- IKnow Knowledge Management System - Database Schema
-- PostgreSQL Database Initialization Script
-- =====================================================
-- Version: 1.0.0
-- Created: 2026-02-10
-- Description: Complete database schema for iknow project
-- =====================================================

-- Drop tables if they exist (in dependency order)
DROP TABLE IF EXISTS task_statistics CASCADE;
DROP TABLE IF EXISTS task_logs CASCADE;
DROP TABLE IF EXISTS files CASCADE;
DROP TABLE IF EXISTS weibo_posts CASCADE;
DROP TABLE IF EXISTS weibo_tasks CASCADE;
DROP TABLE IF EXISTS github_tasks CASCADE;
DROP TABLE IF EXISTS tasks CASCADE;
DROP TABLE IF EXISTS task_modules CASCADE;
DROP TABLE IF EXISTS system_config CASCADE;

-- =====================================================
-- 1. task_modules - 任务模块定义表
-- =====================================================
-- 定义系统支持的所有任务模块（GitHub、WeChat、Weibo、RSS等）
CREATE TABLE task_modules (
    id                SERIAL PRIMARY KEY,
    name              VARCHAR(50) NOT NULL UNIQUE,        -- 模块名称: github, wechat, weibo, rss
    display_name      VARCHAR(100) NOT NULL,             -- 显示名称: GitHub, 微信, 微博, RSS
    description       TEXT,                              -- 模块描述
    icon              VARCHAR(100),                       -- 图标名称
    color             VARCHAR(20),                        -- 模块颜色
    status            VARCHAR(20) NOT NULL DEFAULT 'active', -- active/inactive/deprecated
    sort_order        INTEGER NOT NULL DEFAULT 0,         -- 排序顺序
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_task_modules_status ON task_modules(status);
CREATE INDEX idx_task_modules_sort ON task_modules(sort_order);

-- 触发器: 自动更新 updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_task_modules_updated_at
    BEFORE UPDATE ON task_modules
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- 2. tasks - 主任务表
-- =====================================================
-- 记录所有类型任务的通用信息
CREATE TABLE tasks (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    module_id         INTEGER NOT NULL REFERENCES task_modules(id) ON DELETE CASCADE,
    status            VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending/running/completed/failed/cancelled
    message           VARCHAR(500),                          -- 任务状态消息
    error             TEXT,                                 -- 错误信息（失败时）
    progress          DECIMAL(5,2) DEFAULT 0.00,           -- 进度百分比 (0.00 - 100.00)
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at        TIMESTAMP,                             -- 任务开始时间
    completed_at      TIMESTAMP,                             -- 任务完成时间
    metadata          JSONB DEFAULT '{}',                    -- 任务元数据（扩展字段）
    -- 派生字段索引优化
    _status_sort      INTEGER GENERATED ALWAYS AS (
        CASE status
            WHEN 'pending' THEN 1
            WHEN 'running' THEN 2
            WHEN 'completed' THEN 3
            WHEN 'failed' THEN 4
            WHEN 'cancelled' THEN 5
            ELSE 999
        END
    ) STORED
);

-- 索引
CREATE INDEX idx_tasks_module_id ON tasks(module_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_created_at ON tasks(created_at DESC);
CREATE INDEX idx_tasks_status_sort ON tasks(_status_sort, created_at DESC);
CREATE INDEX idx_tasks模块状态排序 ON tasks(module_id, _status_sort, created_at DESC);

-- JSONB 索引（用于元数据查询）
CREATE INDEX idx_tasks_metadata ON tasks USING GIN (metadata);

-- 注释
COMMENT ON TABLE tasks IS '主任务表，记录所有任务的通用信息';
COMMENT ON COLUMN tasks.id IS '任务唯一标识（UUID）';
COMMENT ON COLUMN tasks.module_id IS '所属模块ID';
COMMENT ON COLUMN tasks.status IS '任务状态: pending/running/completed/failed/cancelled';
COMMENT ON COLUMN tasks.progress IS '任务进度百分比 (0.00 - 100.00)';
COMMENT ON COLUMN tasks.metadata IS '任务元数据，用于存储额外配置信息';

-- 触发器: 自动更新 updated_at
CREATE TRIGGER trigger_tasks_updated_at
    BEFORE UPDATE ON tasks
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- 3. github_tasks - GitHub 任务详情表
-- =====================================================
-- 记录 GitHub 仓库下载任务的详细信息
CREATE TABLE github_tasks (
    id                SERIAL PRIMARY KEY,
    task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE UNIQUE,
    repo_url          VARCHAR(500) NOT NULL,                -- 仓库完整URL
    owner             VARCHAR(100) NOT NULL,               -- 仓库所有者
    repo              VARCHAR(100) NOT NULL,               -- 仓库名称
    target_path       VARCHAR(500),                        -- 目标路径（仓库内路径）
    local_dir         VARCHAR(100) NOT NULL DEFAULT 'github', -- 本地存储目录
    local_path        VARCHAR(1000),                       -- 完整本地路径
    files_downloaded  INTEGER NOT NULL DEFAULT 0,          -- 下载的文件数
    directories_created INTEGER NOT NULL DEFAULT 0,       -- 创建的目录数
    total_size        BIGINT NOT NULL DEFAULT 0,           -- 总下载字节数
    branch            VARCHAR(100) NOT NULL DEFAULT 'main', -- Git分支
    github_token      VARCHAR(500),                        -- GitHub API Token（加密存储）
    raw_github_token  VARCHAR(1000),                       -- 原始token（临时字段，用于测试）
    commit_hash       VARCHAR(50),                        -- 下载的commit hash
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 约束
ALTER TABLE github_tasks ADD CONSTRAINT chk_github_tasks_repo_url_valid
    CHECK (repo_url ~ '^https://github\.com/[^/]+/[^/]+$');

-- 索引
CREATE INDEX idx_github_tasks_task_id ON github_tasks(task_id);
CREATE INDEX idx_github_tasks_owner_repo ON github_tasks(owner, repo);
CREATE INDEX idx_github_tasks_created_at ON github_tasks(created_at DESC);

-- 触发器
CREATE TRIGGER trigger_github_tasks_updated_at
    BEFORE UPDATE ON github_tasks
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 注释
COMMENT ON TABLE github_tasks IS 'GitHub任务详情表';
COMMENT ON COLUMN github_tasks.task_id IS '关联的主任务ID';

-- =====================================================
-- 4. weibo_tasks - 微博任务详情表
-- =====================================================
-- 记录微博内容获取任务的详细信息
CREATE TABLE weibo_tasks (
    id                SERIAL PRIMARY KEY,
    task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE UNIQUE,
    user_id           VARCHAR(50) NOT NULL,                -- 微博用户ID
    user_name         VARCHAR(200) NOT NULL,               -- 显示用户名
    user_nickname     VARCHAR(200),                        -- 用户昵称
    avatar_url        VARCHAR(500),                        -- 用户头像URL
    start_date        DATE NOT NULL,                      -- 获取起始日期
    end_date          DATE NOT NULL,                      -- 获取结束日期
    post_types        VARCHAR(100) NOT NULL DEFAULT 'text,image,video,article', -- 帖子类型
    local_dir         VARCHAR(100) NOT NULL DEFAULT 'weibo', -- 本地存储目录
    local_path        VARCHAR(1000),                      -- 完整本地路径
    posts_fetched     INTEGER NOT NULL DEFAULT 0,          -- 获取的帖子数
    posts_filtered    INTEGER NOT NULL DEFAULT 0,          -- 过滤后的帖子数
    markdown_files    INTEGER NOT NULL DEFAULT 0,          -- 生成的Markdown文件数
    weibo_token       VARCHAR(500),                        -- 微博API Token（加密存储）
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 约束
ALTER TABLE weibo_tasks ADD CONSTRAINT chk_weibo_tasks_date_range
    CHECK (end_date >= start_date);

-- 索引
CREATE INDEX idx_weibo_tasks_task_id ON weibo_tasks(task_id);
CREATE INDEX idx_weibo_tasks_user_id ON weibo_tasks(user_id);
CREATE INDEX idx_weibo_tasks_date_range ON weibo_tasks(start_date, end_date);
CREATE INDEX idx_weibo_tasks_created_at ON weibo_tasks(created_at DESC);

-- 触发器
CREATE TRIGGER trigger_weibo_tasks_updated_at
    BEFORE UPDATE ON weibo_tasks
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 注释
COMMENT ON TABLE weibo_tasks IS '微博任务详情表';

-- =====================================================
-- 5. weibo_posts - 微博帖子表
-- =====================================================
-- 存储获取到的微博帖子详细内容
CREATE TABLE weibo_posts (
    id                BIGSERIAL PRIMARY KEY,               -- 使用微博帖子ID作为主键
    task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    user_id           VARCHAR(50) NOT NULL,                -- 发布者用户ID
    user_name         VARCHAR(200) NOT NULL,               -- 发布者用户名
    text              TEXT,                                 -- 帖子正文内容
    post_type         VARCHAR(20) NOT NULL,                -- text/image/video/article
    created_at        TIMESTAMP NOT NULL,                   -- 帖子发布时间
    source            VARCHAR(200),                         -- 发布来源
    images            TEXT[],                               -- 图片URL数组
    videos            TEXT[],                               -- 视频URL数组
    likes             INTEGER NOT NULL DEFAULT 0,           -- 点赞数
    comments          INTEGER NOT NULL DEFAULT 0,           -- 评论数
    reposts           INTEGER NOT NULL DEFAULT 0,           -- 转发数
    url               VARCHAR(500),                         -- 帖子详情URL
    markdown_path    VARCHAR(1000),                        -- 生成的Markdown文件路径
    keywords          TEXT[],                               -- 提取的关键词
    sentiment_score   DECIMAL(3,2),                        -- 情感分析分数 (-1.00 ~ 1.00)
    tags              TEXT[],                               -- 标签
    location          VARCHAR(200),                         -- 发布地点
    device            VARCHAR(100),                         -- 发布设备
    raw_data          JSONB,                                -- 原始数据（完整JSON）
    imported_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_weibo_posts_task_id ON weibo_posts(task_id);
CREATE INDEX idx_weibo_posts_user_id ON weibo_posts(user_id);
CREATE INDEX idx_weibo_posts_post_type ON weibo_posts(post_type);
CREATE INDEX idx_weibo_posts_created_at ON weibo_posts(created_at DESC);
CREATE INDEX idx_weibo_posts_tags ON weibo_posts USING GIN (tags);
CREATE INDEX idx_weibo_posts_keywords ON weibo_posts USING GIN (keywords);
CREATE INDEX idx_weibo_posts_text_search ON weibo_posts USING GIN (to_tsvector('chinese', COALESCE(text, '')));

-- 注释
COMMENT ON TABLE weibo_posts IS '微博帖子内容表';
COMMENT ON COLUMN weibo_posts.sentiment_score IS '情感分析分数: -1.00(消极) ~ 1.00(积极)';

-- =====================================================
-- 6. files - 文件记录表
-- =====================================================
-- 记录所有下载的文件元信息
CREATE TABLE files (
    id                BIGSERIAL PRIMARY KEY,
    task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    module_id         INTEGER NOT NULL REFERENCES task_modules(id),
    file_name         VARCHAR(500) NOT NULL,               -- 文件名
    file_path         VARCHAR(1000) NOT NULL,               -- 完整文件路径
    file_type         VARCHAR(20) NOT NULL DEFAULT 'file',  -- file/directory/symlink
    file_size         BIGINT NOT NULL DEFAULT 0,           -- 文件大小（字节）
    file_hash         VARCHAR(64),                         -- 文件SHA256哈希
    mime_type         VARCHAR(100),                        -- MIME类型
    download_url      VARCHAR(1000),                       -- 下载来源URL
    html_url          VARCHAR(1000),                       -- 在线查看URL
    content_preview   TEXT,                                 -- 内容预览（前1000字符）
    is_processed      BOOLEAN NOT NULL DEFAULT FALSE,       -- 是否已处理
    processing_status VARCHAR(20) DEFAULT 'pending',       -- 处理状态: pending/processing/done/failed
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_files_task_id ON files(task_id);
CREATE INDEX idx_files_module_id ON files(module_id);
CREATE INDEX idx_files_file_hash ON files(file_hash) WHERE file_hash IS NOT NULL;
CREATE INDEX idx_files_file_type ON files(file_type);
CREATE INDEX idx_files_mime_type ON files(mime_type);
CREATE INDEX idx_files_created_at ON files(created_at DESC);

-- 注释
COMMENT ON TABLE files IS '下载文件元数据表';

-- =====================================================
-- 7. task_logs - 任务日志表
-- =====================================================
-- 记录任务执行过程中的日志
CREATE TABLE task_logs (
    id                BIGSERIAL PRIMARY KEY,
    task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    level             VARCHAR(10) NOT NULL,                -- DEBUG/INFO/WARNING/ERROR/CRITICAL
    message           TEXT NOT NULL,                       -- 日志消息
    details           JSONB,                               -- 详细信息
    module            VARCHAR(50),                         -- 日志来源模块
    function_name     VARCHAR(100),                       -- 日志来源函数
    line_number       INTEGER,                             -- 日志来源行号
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_task_logs_task_id ON task_logs(task_id);
CREATE INDEX idx_task_logs_level ON task_logs(level);
CREATE INDEX idx_task_logs_created_at ON task_logs(created_at DESC);
CREATE INDEX idx_task_logs_module ON task_logs(module);

-- 日志清理建议：定期清理旧日志
-- CREATE TABLE task_logs_archive (LIKE task_logs);

-- =====================================================
-- 8. system_config - 系统配置表
-- =====================================================
-- 存储系统级键值配置
CREATE TABLE system_config (
    key                VARCHAR(100) PRIMARY KEY,
    value              TEXT NOT NULL,
    description        TEXT,
    value_type         VARCHAR(20) NOT NULL DEFAULT 'string', -- string/integer/boolean/json
    is_encrypted       BOOLEAN NOT NULL DEFAULT FALSE,        -- 是否加密存储
    is_public          BOOLEAN NOT NULL DEFAULT FALSE,        -- 是否可公开访问
    created_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 触发器
CREATE TRIGGER trigger_system_config_updated_at
    BEFORE UPDATE ON system_config
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- 9. task_statistics - 任务统计表
-- =====================================================
-- 按日期和模块统计任务执行情况
CREATE TABLE task_statistics (
    id                SERIAL PRIMARY KEY,
    date              DATE NOT NULL,
    module_id         INTEGER NOT NULL REFERENCES task_modules(id) ON DELETE CASCADE,
    total_tasks       INTEGER NOT NULL DEFAULT 0,
    completed_tasks   INTEGER NOT NULL DEFAULT 0,
    failed_tasks      INTEGER NOT NULL DEFAULT 0,
    running_tasks     INTEGER NOT NULL DEFAULT 0,
    pending_tasks     INTEGER NOT NULL DEFAULT 0,
    cancelled_tasks   INTEGER NOT NULL DEFAULT 0,
    total_files       INTEGER NOT NULL DEFAULT 0,
    total_size        BIGINT NOT NULL DEFAULT 0,
    avg_duration      INTEGER,                             -- 平均执行时长（秒）
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (date, module_id)
);

-- 索引
CREATE INDEX idx_task_statistics_date ON task_statistics(date DESC);
CREATE INDEX idx_task_statistics_module_id ON task_statistics(module_id);
CREATE INDEX idx_task_statistics_date_module ON task_statistics(date DESC, module_id);

-- 触发器
CREATE TRIGGER trigger_task_statistics_updated_at
    BEFORE UPDATE ON task_statistics
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- 10. 视图 (Views)
-- =====================================================

-- 任务概览视图（包含任务详情和模块信息）
CREATE OR REPLACE VIEW task_overview AS
SELECT
    t.id,
    t.module_id,
    tm.name AS module_name,
    tm.display_name AS module_display_name,
    tm.icon AS module_icon,
    tm.color AS module_color,
    t.status,
    t.message,
    t.error,
    t.progress,
    t.created_at,
    t.started_at,
    t.completed_at,
    t.metadata,
    -- GitHub 特定字段
    gt.repo_url,
    gt.owner,
    gt.repo,
    gt.branch,
    gt.local_path,
    gt.files_downloaded,
    gt.total_size,
    -- Weibo 特定字段
    wt.user_id,
    wt.user_name,
    wt.start_date,
    wt.end_date,
    wt.posts_fetched,
    wt.markdown_files,
    -- 计算字段
    CASE
        WHEN t.completed_at IS NOT NULL AND t.started_at IS NOT NULL
        THEN EXTRACT(EPOCH FROM (t.completed_at - t.started_at))::INTEGER
        ELSE NULL
    END AS duration_seconds
FROM tasks t
JOIN task_modules tm ON t.module_id = tm.id
LEFT JOIN github_tasks gt ON t.id = gt.task_id
LEFT JOIN weibo_tasks wt ON t.id = wt.task_id;

-- 统计汇总视图
CREATE OR REPLACE VIEW daily_summary AS
SELECT
    date,
    SUM(total_tasks) AS total_tasks,
    SUM(completed_tasks) AS completed_tasks,
    SUM(failed_tasks) AS failed_tasks,
    SUM(running_tasks) AS running_tasks,
    SUM(pending_tasks) AS pending_tasks,
    SUM(total_files) AS total_files,
    SUM(total_size) AS total_size,
    ROUND(100.0 * SUM(completed_tasks) / NULLIF(SUM(total_tasks), 0), 2) AS success_rate
FROM task_statistics
GROUP BY date
ORDER BY date DESC;

-- =====================================================
-- 11. 初始化数据 (Initial Data)
-- =====================================================

-- 插入任务模块
INSERT INTO task_modules (name, display_name, description, icon, color, status, sort_order) VALUES
('github', 'GitHub', 'GitHub 仓库内容下载', 'github', '#24292e', 'active', 1),
('wechat', '微信', '微信公众号文章获取', 'message-square', '#07c160', 'inactive', 2),
('weibo', '微博', '微博内容获取', 'hash', '#e6162d', 'active', 3),
('rss', 'RSS', 'RSS 订阅源内容获取', 'rss', '#ff6600', 'inactive', 4);

-- 插入系统配置
INSERT INTO system_config (key, value, description, value_type, is_public) VALUES
('max_concurrent_tasks', '5', '最大并发任务数', 'integer', TRUE),
('task_timeout', '3600', '任务超时时间（秒）', 'integer', TRUE),
('download_dir', 'download', '默认下载目录', 'string', FALSE),
('enable_auto_cleanup', 'true', '启用自动清理', 'boolean', TRUE),
('cleanup_days', '30', '清理超过多少天的记录', 'integer', TRUE),
('enable_notification', 'false', '启用通知', 'boolean', TRUE);

-- =====================================================
-- 12. 实用函数 (Utility Functions)
-- =====================================================

-- 创建任务统计记录的函数
CREATE OR REPLACE FUNCTION upsert_task_statistics(
    p_date DATE,
    p_module_id INTEGER,
    p_total_tasks INTEGER DEFAULT 0,
    p_completed_tasks INTEGER DEFAULT 0,
    p_failed_tasks INTEGER DEFAULT 0,
    p_running_tasks INTEGER DEFAULT 0,
    p_pending_tasks INTEGER DEFAULT 0,
    p_cancelled_tasks INTEGER DEFAULT 0,
    p_total_files INTEGER DEFAULT 0,
    p_total_size BIGINT DEFAULT 0
) RETURNS VOID AS $$
BEGIN
    INSERT INTO task_statistics (
        date, module_id, total_tasks, completed_tasks, failed_tasks,
        running_tasks, pending_tasks, cancelled_tasks, total_files, total_size
    ) VALUES (
        p_date, p_module_id, p_total_tasks, p_completed_tasks, p_failed_tasks,
        p_running_tasks, p_pending_tasks, p_cancelled_tasks, p_total_files, p_total_size
    )
    ON CONFLICT (date, module_id)
    DO UPDATE SET
        total_tasks = EXCLUDED.total_tasks,
        completed_tasks = EXCLUDED.completed_tasks,
        failed_tasks = EXCLUDED.failed_tasks,
        running_tasks = EXCLUDED.running_tasks,
        pending_tasks = EXCLUDED.pending_tasks,
        cancelled_tasks = EXCLUDED.cancelled_tasks,
        total_files = EXCLUDED.total_files,
        total_size = EXCLUDED.total_size;
END;
$$ LANGUAGE plpgsql;

-- 获取任务模块ID的函数
CREATE OR REPLACE FUNCTION get_module_id(p_name VARCHAR) RETURNS INTEGER AS $$
    SELECT id FROM task_modules WHERE name = p_name LIMIT 1;
$$ LANGUAGE SQL STABLE;

-- =====================================================
-- 13. 权限设置 (Optional - for production)
-- =====================================================

-- 取消注释以创建专用用户
/*
-- 创建只读用户
CREATE USER IF NOT EXISTS iknow_readonly WITH PASSWORD 'readonly_password';
GRANT CONNECT ON DATABASE iknow TO iknow_readonly;
GRANT USAGE ON SCHEMA public TO iknow_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO iknow_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO iknow_readonly;

-- 创建应用用户
CREATE USER IF NOT EXISTS iknow_app WITH PASSWORD 'app_password';
GRANT CONNECT ON DATABASE iknow TO iknow_app;
GRANT USAGE ON SCHEMA public TO iknow_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO iknow_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO iknow_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO iknow_app;
*/

-- =====================================================
-- 数据库初始化完成
-- =====================================================
