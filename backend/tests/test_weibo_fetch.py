"""
测试微博 fetch 接口：用户ID 1076031402400261 访问 POST /api/weibo/fetch
"""
import pytest
from fastapi.testclient import TestClient

# 从 main 导入 app，需在 backend 目录或 PYTHONPATH 包含 backend 时运行
import sys
from pathlib import Path

backend_root = Path(__file__).resolve().parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))

from main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_weibo_fetch_with_user_id_1076031402400261(client: TestClient):
    """用户ID 填入 1076031402400261 访问 /api/weibo/fetch，应返回 200 且包含 task_id"""
    response = client.post(
        "/api/weibo/fetch",
        json={"user_id": "1076031402400261"},
    )
    assert response.status_code == 200, (
        f"期望 200，实际 {response.status_code}，响应: {response.text}"
    )
    data = response.json()
    assert "task_id" in data, f"响应应包含 task_id，实际: {data}"
    assert "message" in data, f"响应应包含 message，实际: {data}"
    assert data["message"] == "任务已创建"
