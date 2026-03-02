"""
检查 weibo_posts 表各字段在现有数据中的使用情况，用于判断必要/冗余。
需在 backend 目录下运行: python scripts/check_weibo_posts_columns.py
"""
import asyncio
import os
import sys

# 确保 backend 在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


async def main():
    from app.core.database import execute_query

    # 1. 获取表的所有列名（按顺序）
    cols_result = await execute_query("""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = 'weibo_posts'
        ORDER BY ordinal_position
    """)
    if not cols_result:
        print("未找到表 weibo_posts，请确认数据库已迁移且表存在。")
        return

    columns = [r["column_name"] for r in cols_result]
    print(f"表 weibo_posts 共 {len(columns)} 列\n")

    # 2. 总行数
    total_result = await execute_query("SELECT COUNT(*) AS cnt FROM weibo_posts")
    total = total_result[0]["cnt"] if total_result else 0
    print(f"总行数: {total}\n")
    if total == 0:
        print("表中无数据，仅能根据 schema 与代码使用情况做判断。\n")

    # 3. 各列非空/非默认填充情况
    print("=" * 80)
    print(f"{'列名':<28} {'类型':<14} {'可空':<6} {'非空数':<10} {'填充率':<10} {'说明'}")
    print("=" * 80)

    for row in cols_result:
        col = row["column_name"]
        dtype = (row["data_type"] or "")[:14]
        nullable = "YES" if row["is_nullable"] == "YES" else "NO"

        if total == 0:
            non_null = 0
            fill_pct = "N/A"
        else:
            try:
                r = await execute_query(
                    f"SELECT COUNT(*) AS cnt FROM weibo_posts WHERE {col} IS NOT NULL"
                )
                non_null = r[0]["cnt"] if r else 0
                fill_pct = f"{100 * non_null / total:.1f}%" if total else "N/A"
            except Exception as e:
                non_null = "err"
                fill_pct = str(e)[:20]

        # 简短说明（可根据需要扩展）
        note = ""
        if col in ("id", "task_id", "weibo_post_id", "user_id", "user_name", "created_at", "post_type"):
            note = "主键/关联/必填"
        elif col in ("is_valuable", "is_full_content_fetched", "is_deleted"):
            note = "业务状态"
        elif col in ("markdown_path", "keywords", "sentiment_score", "tags", "location", "device", "raw_data"):
            note = "代码未写入"
        print(f"{col:<28} {dtype:<14} {nullable:<6} {non_null:<10} {fill_pct:<10} {note}")

    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
