"""Drop redundant weibo_posts columns, make created_at nullable

Revision ID: 005
Revises: 004
Create Date: 2026-03-02

- 删除未使用冗余列: markdown_path, keywords, sentiment_score, tags, location, device, raw_data
- created_at 改为可空，表示微博发布时间（来自 API）；爬取时间由 imported_at 表示
"""
from typing import Sequence, Union

from alembic import op

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 先删除依赖这些列的索引
    op.execute("DROP INDEX IF EXISTS idx_weibo_posts_tags")
    op.execute("DROP INDEX IF EXISTS idx_weibo_posts_keywords")

    # 删除冗余列（当前代码未写入）
    for col in (
        "markdown_path",
        "keywords",
        "sentiment_score",
        "tags",
        "location",
        "device",
        "raw_data",
    ):
        op.execute(f"ALTER TABLE weibo_posts DROP COLUMN IF EXISTS {col}")

    # created_at 改为可空：表示微博发布时间（API 可能无），爬取时间用 imported_at
    op.execute("ALTER TABLE weibo_posts ALTER COLUMN created_at DROP NOT NULL")


def downgrade() -> None:
    op.execute("ALTER TABLE weibo_posts ALTER COLUMN created_at SET NOT NULL")

    op.execute("ALTER TABLE weibo_posts ADD COLUMN IF NOT EXISTS markdown_path VARCHAR(1000)")
    op.execute("ALTER TABLE weibo_posts ADD COLUMN IF NOT EXISTS keywords TEXT[]")
    op.execute("ALTER TABLE weibo_posts ADD COLUMN IF NOT EXISTS sentiment_score DECIMAL(3,2)")
    op.execute("ALTER TABLE weibo_posts ADD COLUMN IF NOT EXISTS tags TEXT[]")
    op.execute("ALTER TABLE weibo_posts ADD COLUMN IF NOT EXISTS location VARCHAR(200)")
    op.execute("ALTER TABLE weibo_posts ADD COLUMN IF NOT EXISTS device VARCHAR(100)")
    op.execute("ALTER TABLE weibo_posts ADD COLUMN IF NOT EXISTS raw_data JSONB")

    op.execute("CREATE INDEX IF NOT EXISTS idx_weibo_posts_tags ON weibo_posts USING GIN (tags)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_weibo_posts_keywords ON weibo_posts USING GIN (keywords)")
