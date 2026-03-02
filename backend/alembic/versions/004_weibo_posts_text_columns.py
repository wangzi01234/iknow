"""Extend weibo_posts short_content and url to TEXT (was VARCHAR(500))

Revision ID: 004
Revises: 003
Create Date: 2026-03-02

"""
from typing import Sequence, Union

from alembic import op

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # short_content 用于预览，可能超过 500 字；url 也可能较长
    op.execute("ALTER TABLE weibo_posts ALTER COLUMN short_content TYPE TEXT USING short_content::text")
    op.execute("ALTER TABLE weibo_posts ALTER COLUMN url TYPE TEXT USING url::text")


def downgrade() -> None:
    op.execute("ALTER TABLE weibo_posts ALTER COLUMN short_content TYPE VARCHAR(500) USING left(short_content, 500)")
    op.execute("ALTER TABLE weibo_posts ALTER COLUMN url TYPE VARCHAR(500) USING left(url, 500)")
