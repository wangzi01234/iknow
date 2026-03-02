"""Initial database schema for IKnow Knowledge Management System

Revision ID: 001
Revises:
Create Date: 2026-02-10

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # =====================================================
    # 1. task_modules - 任务模块定义表
    # =====================================================
    op.execute("""
        CREATE TABLE task_modules (
            id                SERIAL PRIMARY KEY,
            name              VARCHAR(50) NOT NULL UNIQUE,
            display_name      VARCHAR(100) NOT NULL,
            description       TEXT,
            icon              VARCHAR(100),
            color             VARCHAR(20),
            status            VARCHAR(20) NOT NULL DEFAULT 'active',
            sort_order        INTEGER NOT NULL DEFAULT 0,
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("CREATE INDEX idx_task_modules_status ON task_modules(status)")
    op.execute("CREATE INDEX idx_task_modules_sort ON task_modules(sort_order)")

    # =====================================================
    # 2. tasks - 主任务表
    # =====================================================
    op.execute("""
        CREATE TABLE tasks (
            id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            module_id         INTEGER NOT NULL REFERENCES task_modules(id) ON DELETE CASCADE,
            status            VARCHAR(20) NOT NULL DEFAULT 'pending',
            message           VARCHAR(500),
            error             TEXT,
            progress          DECIMAL(5,2) DEFAULT 0.00,
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            started_at        TIMESTAMP,
            completed_at      TIMESTAMP,
            metadata          JSONB DEFAULT '{}',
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
        )
    """)

    op.execute("CREATE INDEX idx_tasks_module_id ON tasks(module_id)")
    op.execute("CREATE INDEX idx_tasks_status ON tasks(status)")
    op.execute("CREATE INDEX idx_tasks_created_at ON tasks(created_at DESC)")
    op.execute("CREATE INDEX idx_tasks_status_sort ON tasks(_status_sort, created_at DESC)")
    op.execute("CREATE INDEX idx_tasks_module_status_sort ON tasks(module_id, _status_sort, created_at DESC)")
    op.execute("CREATE INDEX idx_tasks_metadata ON tasks USING GIN (metadata)")

    # =====================================================
    # 3. github_tasks - GitHub 任务详情表
    # =====================================================
    op.execute("""
        CREATE TABLE github_tasks (
            id                SERIAL PRIMARY KEY,
            task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE UNIQUE,
            repo_url          VARCHAR(500) NOT NULL,
            owner             VARCHAR(100) NOT NULL,
            repo              VARCHAR(100) NOT NULL,
            target_path       VARCHAR(500),
            local_dir         VARCHAR(100) NOT NULL DEFAULT 'github',
            local_path        VARCHAR(1000),
            files_downloaded  INTEGER NOT NULL DEFAULT 0,
            directories_created INTEGER NOT NULL DEFAULT 0,
            total_size        BIGINT NOT NULL DEFAULT 0,
            branch            VARCHAR(100) NOT NULL DEFAULT 'main',
            github_token      VARCHAR(500),
            raw_github_token  VARCHAR(1000),
            commit_hash       VARCHAR(50),
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT chk_github_tasks_repo_url_valid CHECK (repo_url ~ '^https://github\\.com/[^/]+/[^/]+$')
        )
    """)

    op.execute("CREATE INDEX idx_github_tasks_task_id ON github_tasks(task_id)")
    op.execute("CREATE INDEX idx_github_tasks_owner_repo ON github_tasks(owner, repo)")
    op.execute("CREATE INDEX idx_github_tasks_created_at ON github_tasks(created_at DESC)")

    # =====================================================
    # 4. weibo_tasks - 微博任务详情表
    # =====================================================
    op.execute("""
        CREATE TABLE weibo_tasks (
            id                SERIAL PRIMARY KEY,
            task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE UNIQUE,
            user_id           VARCHAR(50) NOT NULL,
            user_name         VARCHAR(200) NOT NULL,
            user_nickname     VARCHAR(200),
            avatar_url        VARCHAR(500),
            start_date        DATE NOT NULL,
            end_date          DATE NOT NULL,
            post_types        VARCHAR(100) NOT NULL DEFAULT 'text,image,video,article',
            local_dir         VARCHAR(100) NOT NULL DEFAULT 'weibo',
            local_path        VARCHAR(1000),
            posts_fetched     INTEGER NOT NULL DEFAULT 0,
            posts_filtered    INTEGER NOT NULL DEFAULT 0,
            markdown_files    INTEGER NOT NULL DEFAULT 0,
            weibo_token       VARCHAR(500),
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT chk_weibo_tasks_date_range CHECK (end_date >= start_date)
        )
    """)

    op.execute("CREATE INDEX idx_weibo_tasks_task_id ON weibo_tasks(task_id)")
    op.execute("CREATE INDEX idx_weibo_tasks_user_id ON weibo_tasks(user_id)")
    op.execute("CREATE INDEX idx_weibo_tasks_date_range ON weibo_tasks(start_date, end_date)")
    op.execute("CREATE INDEX idx_weibo_tasks_created_at ON weibo_tasks(created_at DESC)")

    # =====================================================
    # 5. weibo_posts - 微博帖子表
    # =====================================================
    op.execute("""
        CREATE TABLE weibo_posts (
            id                BIGSERIAL PRIMARY KEY,
            task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            user_id           VARCHAR(50) NOT NULL,
            user_name         VARCHAR(200) NOT NULL,
            text              TEXT,
            post_type         VARCHAR(20) NOT NULL,
            created_at        TIMESTAMP NOT NULL,
            source            VARCHAR(200),
            images            TEXT[],
            videos            TEXT[],
            likes             INTEGER NOT NULL DEFAULT 0,
            comments          INTEGER NOT NULL DEFAULT 0,
            reposts           INTEGER NOT NULL DEFAULT 0,
            url               VARCHAR(500),
            markdown_path    VARCHAR(1000),
            keywords          TEXT[],
            sentiment_score   DECIMAL(3,2),
            tags              TEXT[],
            location          VARCHAR(200),
            device            VARCHAR(100),
            raw_data          JSONB,
            imported_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("CREATE INDEX idx_weibo_posts_task_id ON weibo_posts(task_id)")
    op.execute("CREATE INDEX idx_weibo_posts_user_id ON weibo_posts(user_id)")
    op.execute("CREATE INDEX idx_weibo_posts_post_type ON weibo_posts(post_type)")
    op.execute("CREATE INDEX idx_weibo_posts_created_at ON weibo_posts(created_at DESC)")
    op.execute("CREATE INDEX idx_weibo_posts_tags ON weibo_posts USING GIN (tags)")
    op.execute("CREATE INDEX idx_weibo_posts_keywords ON weibo_posts USING GIN (keywords)")

    # =====================================================
    # 6. files - 文件记录表
    # =====================================================
    op.execute("""
        CREATE TABLE files (
            id                BIGSERIAL PRIMARY KEY,
            task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            module_id         INTEGER NOT NULL REFERENCES task_modules(id),
            file_name         VARCHAR(500) NOT NULL,
            file_path         VARCHAR(1000) NOT NULL,
            file_type         VARCHAR(20) NOT NULL DEFAULT 'file',
            file_size         BIGINT NOT NULL DEFAULT 0,
            file_hash         VARCHAR(64),
            mime_type         VARCHAR(100),
            download_url      VARCHAR(1000),
            html_url          VARCHAR(1000),
            content_preview   TEXT,
            is_processed      BOOLEAN NOT NULL DEFAULT FALSE,
            processing_status VARCHAR(20) DEFAULT 'pending',
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("CREATE INDEX idx_files_task_id ON files(task_id)")
    op.execute("CREATE INDEX idx_files_module_id ON files(module_id)")
    op.execute("CREATE INDEX idx_files_file_hash ON files(file_hash) WHERE file_hash IS NOT NULL")
    op.execute("CREATE INDEX idx_files_file_type ON files(file_type)")
    op.execute("CREATE INDEX idx_files_mime_type ON files(mime_type)")
    op.execute("CREATE INDEX idx_files_created_at ON files(created_at DESC)")

    # =====================================================
    # 7. task_logs - 任务日志表
    # =====================================================
    op.execute("""
        CREATE TABLE task_logs (
            id                BIGSERIAL PRIMARY KEY,
            task_id           UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            level             VARCHAR(10) NOT NULL,
            message           TEXT NOT NULL,
            details           JSONB,
            module            VARCHAR(50),
            function_name     VARCHAR(100),
            line_number       INTEGER,
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("CREATE INDEX idx_task_logs_task_id ON task_logs(task_id)")
    op.execute("CREATE INDEX idx_task_logs_level ON task_logs(level)")
    op.execute("CREATE INDEX idx_task_logs_created_at ON task_logs(created_at DESC)")
    op.execute("CREATE INDEX idx_task_logs_module ON task_logs(module)")

    # =====================================================
    # 8. system_config - 系统配置表
    # =====================================================
    op.execute("""
        CREATE TABLE system_config (
            key                VARCHAR(100) PRIMARY KEY,
            value              TEXT NOT NULL,
            description        TEXT,
            value_type         VARCHAR(20) NOT NULL DEFAULT 'string',
            is_encrypted       BOOLEAN NOT NULL DEFAULT FALSE,
            is_public          BOOLEAN NOT NULL DEFAULT FALSE,
            created_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # =====================================================
    # 9. task_statistics - 任务统计表
    # =====================================================
    op.execute("""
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
            avg_duration      INTEGER,
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (date, module_id)
        )
    """)

    op.execute("CREATE INDEX idx_task_statistics_date ON task_statistics(date DESC)")
    op.execute("CREATE INDEX idx_task_statistics_module_id ON task_statistics(module_id)")
    op.execute("CREATE INDEX idx_task_statistics_date_module ON task_statistics(date DESC, module_id)")

    # =====================================================
    # 10. 触发器和函数
    # =====================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
    """)

    op.execute("CREATE TRIGGER trigger_tasks_updated_at BEFORE UPDATE ON tasks FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()")
    op.execute("CREATE TRIGGER trigger_task_modules_updated_at BEFORE UPDATE ON task_modules FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()")
    op.execute("CREATE TRIGGER trigger_github_tasks_updated_at BEFORE UPDATE ON github_tasks FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()")
    op.execute("CREATE TRIGGER trigger_weibo_tasks_updated_at BEFORE UPDATE ON weibo_tasks FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()")
    op.execute("CREATE TRIGGER trigger_system_config_updated_at BEFORE UPDATE ON system_config FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()")
    op.execute("CREATE TRIGGER trigger_task_statistics_updated_at BEFORE UPDATE ON task_statistics FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()")

    # =====================================================
    # 11. 视图
    # =====================================================
    op.execute("""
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
            gt.repo_url,
            gt.owner,
            gt.repo,
            gt.branch,
            gt.local_path,
            gt.files_downloaded,
            gt.total_size,
            wt.user_id,
            wt.user_name,
            wt.start_date,
            wt.end_date,
            wt.posts_fetched,
            wt.markdown_files,
            CASE
                WHEN t.completed_at IS NOT NULL AND t.started_at IS NOT NULL
                THEN EXTRACT(EPOCH FROM (t.completed_at - t.started_at))::INTEGER
                ELSE NULL
            END AS duration_seconds
        FROM tasks t
        JOIN task_modules tm ON t.module_id = tm.id
        LEFT JOIN github_tasks gt ON t.id = gt.task_id
        LEFT JOIN weibo_tasks wt ON t.id = wt.task_id
    """)

    op.execute("""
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
        ORDER BY date DESC
    """)

    # =====================================================
    # 12. 初始化数据
    # =====================================================
    op.execute("""
        INSERT INTO task_modules (name, display_name, description, icon, color, status, sort_order) VALUES
        ('github', 'GitHub', 'GitHub 仓库内容下载', 'github', '#24292e', 'active', 1),
        ('wechat', '微信', '微信公众号文章获取', 'message-square', '#07c160', 'inactive', 2),
        ('weibo', '微博', '微博内容获取', 'hash', '#e6162d', 'active', 3),
        ('rss', 'RSS', 'RSS 订阅源内容获取', 'rss', '#ff6600', 'inactive', 4)
    """)

    op.execute("""
        INSERT INTO system_config (key, value, description, value_type, is_public) VALUES
        ('max_concurrent_tasks', '5', '最大并发任务数', 'integer', TRUE),
        ('task_timeout', '3600', '任务超时时间（秒）', 'integer', TRUE),
        ('download_dir', 'download', '默认下载目录', 'string', FALSE),
        ('enable_auto_cleanup', 'true', '启用自动清理', 'boolean', TRUE),
        ('cleanup_days', '30', '清理超过多少天的记录', 'integer', TRUE),
        ('enable_notification', 'false', '启用通知', 'boolean', TRUE)
    """)


def downgrade() -> None:
    # Drop views first
    op.execute("DROP VIEW IF EXISTS daily_summary")
    op.execute("DROP VIEW IF EXISTS task_overview")

    # Drop triggers
    op.execute("DROP TRIGGER IF EXISTS trigger_tasks_updated_at ON tasks")
    op.execute("DROP TRIGGER IF EXISTS trigger_task_modules_updated_at ON task_modules")
    op.execute("DROP TRIGGER IF EXISTS trigger_github_tasks_updated_at ON github_tasks")
    op.execute("DROP TRIGGER IF EXISTS trigger_weibo_tasks_updated_at ON weibo_tasks")
    op.execute("DROP TRIGGER IF EXISTS trigger_system_config_updated_at ON system_config")
    op.execute("DROP TRIGGER IF EXISTS trigger_task_statistics_updated_at ON task_statistics")

    # Drop tables in reverse dependency order
    op.execute("DROP TABLE IF EXISTS task_statistics CASCADE")
    op.execute("DROP TABLE IF EXISTS system_config CASCADE")
    op.execute("DROP TABLE IF EXISTS task_logs CASCADE")
    op.execute("DROP TABLE IF EXISTS files CASCADE")
    op.execute("DROP TABLE IF EXISTS weibo_posts CASCADE")
    op.execute("DROP TABLE IF EXISTS weibo_tasks CASCADE")
    op.execute("DROP TABLE IF EXISTS github_tasks CASCADE")
    op.execute("DROP TABLE IF EXISTS tasks CASCADE")
    op.execute("DROP TABLE IF EXISTS task_modules CASCADE")

    # Drop function
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column()")
