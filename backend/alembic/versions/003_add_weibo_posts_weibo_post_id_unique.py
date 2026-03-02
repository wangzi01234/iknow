"""Add UNIQUE on weibo_posts.weibo_post_id for ON CONFLICT

Revision ID: 003
Revises: 002
Create Date: 2026-03-02

"""
from typing import Sequence, Union

from alembic import op

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 为 ON CONFLICT (weibo_post_id) 提供唯一约束；先删重复项（保留 id 最小的一行）
    op.execute("""
        DELETE FROM weibo_posts a
        USING weibo_posts b
        WHERE a.weibo_post_id IS NOT NULL
          AND b.weibo_post_id IS NOT NULL
          AND a.weibo_post_id = b.weibo_post_id
          AND a.id > b.id
    """)
    op.execute("""
        ALTER TABLE weibo_posts
        ADD CONSTRAINT weibo_posts_weibo_post_id_key UNIQUE (weibo_post_id)
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE weibo_posts DROP CONSTRAINT IF EXISTS weibo_posts_weibo_post_id_key")
