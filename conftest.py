"""
conftest.py — фикстуры для тестирования ZennoBrowser Public API.
"""

import os
import pytest
import httpx
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("BASE_URL", "http://localhost:8160")
API_TOKEN = os.getenv("API_TOKEN", "")


@pytest.fixture(scope="session")
def client():
    """HTTP-клиент с токеном авторизации (переиспользуется на всю сессию)."""
    with httpx.Client(
        base_url=BASE_URL,
        headers={"Api-Token": API_TOKEN},
        timeout=10.0,
    ) as c:
        yield c


@pytest.fixture(scope="session")
def workspace_id(client):
    """Получаем первый доступный workspaceId."""
    resp = client.get("/v1/workspaces", params={"start": 0, "total": 10})
    if resp.status_code == 200:
        items = resp.json().get("items", [])
        if items:
            return items[0]["workspaceId"]
    return -1


@pytest.fixture()
def created_profile_folder(client, workspace_id):
    """Создаёт папку профилей перед тестом и удаляет после."""
    resp = client.post(
        "/v1/profile_folders",
        params={"name": "TestFolder_auto", "workspaceId": workspace_id, "location": "Local"},
    )
    folder_id = None
    if resp.status_code == 200:
        folder_id = resp.text.strip().strip('"')
    yield folder_id
    if folder_id:
        client.delete(
            f"/v1/profile_folders/{folder_id}",
            params={"workspaceId": workspace_id},
        )


@pytest.fixture()
def created_profile(client, workspace_id):
    """Создаёт профиль перед тестом и удаляет после."""
    resp = client.post(
        "/v1/profiles/create",
        params={
            "name": "TestProfile_auto",
            "workspaceId": workspace_id,
        },
    )
    profile_id = None
    if resp.status_code == 200:
        profile_id = resp.text.strip().strip('"')
    yield profile_id
    if profile_id:
        client.delete(
            f"/v1/profiles/{profile_id}",
            params={"workspaceId": workspace_id},
        )


@pytest.fixture()
def created_proxy(client, workspace_id):
    """Создаёт прокси перед тестом и удаляет после."""
    resp = client.post(
        "/v1/proxies/create",
        params={
            "name": "TestProxy_auto",
            "proxyUri": "http://user:pass@127.0.0.1:8080",
            "workspaceId": workspace_id,
        },
    )
    proxy_id = None
    if resp.status_code == 200:
        try:
            parsed = resp.json()
            if isinstance(parsed, list):
                proxy_id = parsed[0]
            else:
                proxy_id = str(parsed).strip('"')
        except Exception:
            proxy_id = resp.text.strip().strip('"')
    yield proxy_id
    if proxy_id:
        client.delete(
            f"/v1/proxies/{proxy_id}",
            params={"workspaceId": workspace_id},
        )


@pytest.fixture()
def created_proxy_folder(client, workspace_id):
    """Создаёт папку прокси перед тестом и удаляет после."""
    resp = client.post(
        "/v1/proxy_folders",
        params={"name": "TestProxyFolder_auto", "workspaceId": workspace_id},
    )
    folder_id = None
    if resp.status_code == 200:
        folder_id = resp.text.strip().strip('"')
    yield folder_id
    if folder_id:
        client.delete(
            f"/v1/proxy_folders/{folder_id}",
            params={"workspaceId": workspace_id},
        )


@pytest.fixture()
def created_thread(client, workspace_id):
    """Создаёт поток перед тестом и удаляет после."""
    resp = client.post(
        "/v1/threads/create",
        params={"workspaceId": workspace_id},
    )
    thread_token = None
    if resp.status_code == 200:
        try:
            data = resp.json()
            thread_token = data.get("threadToken")
        except Exception:
            pass
    yield thread_token
    if thread_token:
        client.delete(
            f"/v1/threads/{thread_token}",
            params={"workspaceId": workspace_id},
        )


@pytest.fixture()
def launched_browser(client, workspace_id, created_profile):
    """Запускает браузер для профиля и останавливает после теста."""
    if not created_profile:
        yield None
        return
    resp = client.post(
        f"/v1/browser_instances/{created_profile}",
        params={"workspaceId": workspace_id},
    )
    profile_id = created_profile if resp.status_code == 200 else None
    yield profile_id
    if profile_id:
        client.delete(
            f"/v1/browser_instances/{profile_id}",
            params={"workspaceId": workspace_id},
        )
