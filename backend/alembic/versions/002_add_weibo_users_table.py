"""Add weibo_users table and update weibo_posts

Revision ID: 002
Revises: 001
Create Date: 2026-02-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # =====================================================
    # 1. weibo_users - 微博用户表
    # =====================================================
    op.execute("""
        CREATE TABLE IF NOT EXISTS weibo_users (
            id                SERIAL PRIMARY KEY,
            user_id           VARCHAR(50) NOT NULL UNIQUE,
            screen_name       VARCHAR(200) NOT NULL,
            description       TEXT,
            followers_count   BIGINT NOT NULL DEFAULT 0,
            following_count   BIGINT NOT NULL DEFAULT 0,
            friends_count     BIGINT NOT NULL DEFAULT 0,
            statuses_count    BIGINT NOT NULL DEFAULT 0,
            verified          BOOLEAN NOT NULL DEFAULT FALSE,
            verified_reason   VARCHAR(200),
            avatar_url       VARCHAR(500),
            avatar_large_url  VARCHAR(500),
            avatar_hd_url     VARCHAR(500),
            gender           VARCHAR(10),
            province         VARCHAR(50),
            city             VARCHAR(50),
            location         VARCHAR(200),
            url              VARCHAR(500),
            profile_url      VARCHAR(500),
            user_type        VARCHAR(50),
            mbtype           INTEGER DEFAULT 0,
            rank             INTEGER DEFAULT 0,
            raw_user_data     JSONB,
            first_seen_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            last_seen_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("CREATE INDEX idx_weibo_users_user_id ON weibo_users(user_id)")
    op.execute("CREATE INDEX idx_weibo_users_screen_name ON weibo_users(screen_name)")
    op.execute("CREATE INDEX idx_weibo_users_last_seen ON weibo_users(last_seen_at DESC)")

    # =====================================================
    # 2. Update weibo_posts table
    # =====================================================
    # Add post_id (微博原始ID) if not exists
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS weibo_post_id VARCHAR(50)
    """)

    # Add short_content (预览内容，用于列表显示）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS short_content VARCHAR(500)
    """)

    # Add is_full_content_fetched (是否已获取全文）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS is_full_content_fetched BOOLEAN NOT NULL DEFAULT FALSE
    """)

    # Add is_valuable (是否标记为有价值内容）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS is_valuable BOOLEAN NOT NULL DEFAULT FALSE
    """)

    # Add valuable_reason (标记有价值的原因）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS valuable_reason VARCHAR(200)
    """)

    # Add valuable_at (标记有价值的时间）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS valuable_at TIMESTAMP
    """)

    # Add mblog_type (微博类型：original, retweet, comment）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS mblog_type VARCHAR(20) DEFAULT 'original'
    """)

    # Add retweeted_status (转发的原微博信息）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS retweeted_status JSONB
    """)

    # Add pic_ids (图片ID列表）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS pic_ids TEXT[]
    """)

    # Add pic_urls (图片URL列表，更详细的信息）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS pic_urls JSONB
    """)

    # Add video_url (视频URL）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS video_url VARCHAR(500)
    """)

    # Add page_info (分页信息，用于获取更多内容）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS page_info JSONB
    """)

    # Add is_deleted (是否已删除）
    op.execute("""
        ALTER TABLE weibo_posts
        ADD COLUMN IF NOT EXISTS is_deleted BOOLEAN NOT NULL DEFAULT FALSE
    """)

    # Create index for new columns
    op.execute("CREATE INDEX idx_weibo_posts_weibo_post_id ON weibo_posts(weibo_post_id)")
    op.execute("CREATE INDEX idx_weibo_posts_is_valuable ON weibo_posts(is_valuable)")
    op.execute("CREATE INDEX idx_weibo_posts_valuable_at ON weibo_posts(valuable_at DESC) WHERE valuable_at IS NOT NULL")
    op.execute("CREATE INDEX idx_weibo_posts_mis_full_content_fetched ON weibo_posts(is_full_content_fetched) WHERE is_full_content_fetched = FALSE")
    op.execute("CREATE INDEX idx_weibo_posts_mblog_type ON weibo_posts(mblog_type)")

    # =====================================================
    # 3. Create trigger for weibo_users (PostgreSQL 无 CREATE TRIGGER IF NOT EXISTS)
    # =====================================================
    op.execute("DROP TRIGGER IF EXISTS trigger_weibo_users_updated_at ON weibo_users")
    op.execute("""
        CREATE TRIGGER trigger_weibo_users_updated_at
        BEFORE UPDATE ON weibo_users
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()
    """)

    # =====================================================
    # 4. Simplify weibo_tasks table（先删依赖视图再删列）
    # =====================================================
    op.execute("DROP VIEW IF EXISTS task_overview CASCADE")
    op.execute("""
        ALTER TABLE weibo_tasks
        DROP COLUMN IF EXISTS user_name,
        DROP COLUMN IF EXISTS user_nickname,
        DROP COLUMN IF EXISTS avatar_url,
        DROP COLUMN IF EXISTS start_date,
        DROP COLUMN IF EXISTS end_date,
        DROP COLUMN IF EXISTS post_types,
        DROP COLUMN IF EXISTS local_dir,
        DROP COLUMN IF EXISTS local_path,
        DROP COLUMN IF EXISTS posts_filtered,
        DROP COLUMN IF EXISTS markdown_files,
        DROP COLUMN IF EXISTS weibo_token,
        DROP CONSTRAINT IF EXISTS chk_weibo_tasks_date_range
    """)
    # 按简化后的 weibo_tasks 重建 task_overview（仅保留 user_id, posts_fetched）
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
            wt.posts_fetched,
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


def downgrade() -> None:
    # Drop trigger
    op.execute("DROP TRIGGER IF EXISTS trigger_weibo_users_updated_at ON weibo_users")

    # Drop weibo_users table
    op.execute("DROP TABLE IF EXISTS weibo_users CASCADE")

    # Restore weibo_tasks constraints (simplified downgrade)
    # Note: The dropped columns data is lost in downgrade

    # Drop added columns from weibo_posts
    op.execute("""
        ALTER TABLE weibo_posts
        DROP COLUMN IF EXISTS weibo_post_id,
        DROP COLUMN IF EXISTS short_content,
        DROP COLUMN IF EXISTS is_full_content_fetched,
        DROP COLUMN IF EXISTS is_valuable,
        DROP COLUMN IF EXISTS valuable_reason,
        DROP COLUMN IF EXISTS valuable_at,
        DROP COLUMN IF EXISTS mblog_type,
        DROP COLUMN IF EXISTS retweeted_status,
        DROP COLUMN IF EXISTS pic_ids,
        DROP COLUMN IF EXISTS pic_urls,
        DROP COLUMN IF EXISTS video_url,
        DROP COLUMN IF EXISTS page_info,
        DROP COLUMN IF EXISTS is_deleted
    """)

    # Drop indexes
    op.execute("DROP INDEX IF EXISTS idx_weibo_users_user_id")
    op.execute("DROP INDEX IF EXISTS idx_weibo_users_screen_name")
    op.execute("DROP INDEX IF EXISTS idx_weibo_users_last_seen")
    op.execute("DROP INDEX IF EXISTS idx_weibo_posts_weibo_post_id")
    op.execute("DROP INDEX IF EXISTS idx_weibo_posts_is_valuable")
    op.execute("DROP INDEX IF EXISTS idx_weibo_posts_valuable_at")
    op.execute("DROP INDEX IF EXISTS idx_weibo_posts_mis_full_content_fetched")
    op.execute("DROP INDEX IF EXISTS idx_weibo_posts_mblog_type")
